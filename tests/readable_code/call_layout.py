"""The layout rule of the skill `readable-explicit-code` for calls and collections, and the tool that applies it.

A call or a collection (list, set, dict, parenthesized tuple) with two or more elements is written with ONE ELEMENT PER LINE when:

- it is on one line and one of its arguments is itself a call (`FlowRunner(BuiltFlow(...), StepAttempts(...))`), or
- it is on one line and its line is longer than `MAXIMUM_LENGTH_OF_A_PACKED_LINE` characters, or
- it spans several lines but two elements share a line, or the first element sits on the line of the opening bracket, or the closing bracket sits on the line of the last element.

`python -m tests.readable_code.call_layout [--write] [folder or file ...]` lists what breaks the rule; `--write` rewrites it (the syntax tree is compared before and after: a file whose tree
would change is left alone). `readable_rules.py` reports the same problems as the rule `crowded call`.
"""
from __future__ import annotations

import ast
import bisect
import io
import os
import sys
import tokenize
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple

MAXIMUM_LENGTH_OF_A_PACKED_LINE = 100
INDENTATION = "    "
MAXIMUM_NUMBER_OF_PASSES = 40
OPENING_BRACKETS = ("(", "[", "{")
CLOSING_BRACKETS = (")", "]", "}")


@dataclass(frozen=True)
class CrowdedNode:
    line: int
    reason: str
    open_offset: int
    close_offset: int
    piece_spans: Tuple[Tuple[int, int], ...]
    is_fixable: bool


class SourceMap:
    """Turns the (line, byte column) positions of the syntax tree into offsets of the text, and back into lines."""

    text: str
    lines: List[str]
    line_starts: List[int]

    def __init__(self, text: str) -> None:
        self.text = text
        self.lines = text.split("\n")
        self.line_starts = []
        running_offset = 0
        for line_text in self.lines:
            self.line_starts.append(running_offset)
            running_offset += len(line_text) + 1

    def offset_of(self, line_number: int, byte_column: int) -> int:
        line_text = self.lines[line_number - 1]
        line_bytes = line_text.encode("utf-8")
        text_before_the_column = line_bytes[:byte_column].decode("utf-8")
        return self.line_starts[line_number - 1] + len(text_before_the_column)

    def line_of(self, offset: int) -> int:
        return bisect.bisect_right(self.line_starts, offset)

    def line_text(self, line_number: int) -> str:
        return self.lines[line_number - 1].rstrip("\r")

    def indentation_of(self, line_number: int) -> str:
        line_text = self.line_text(line_number)
        stripped_text = line_text.lstrip(" \t")
        return line_text[: len(line_text) - len(stripped_text)]


def _nodes_inside_formatted_strings(tree: ast.AST) -> Set[int]:
    formatted_string_types: List[type] = [ast.JoinedStr]
    template_type = getattr(ast, "TemplateStr", None)
    if template_type is not None:
        formatted_string_types.append(template_type)
    inside: Set[int] = set()
    for node in ast.walk(tree):
        if isinstance(
            node,
            tuple(formatted_string_types),
        ):
            for child in ast.walk(node):
                if child is not node:
                    inside.add(id(child))
    return inside


def _split_at_top_level_commas(inner_text: str) -> Optional[Tuple[List[Tuple[int, int]], bool, bool]]:
    """(spans of the elements, has a comment, has a string on several lines), or None when the text cannot be read."""
    wrapped_text = "(" + inner_text + ")"
    wrapped_map = SourceMap(wrapped_text)
    comma_offsets: List[int] = []
    has_comment = False
    has_multiline_string = False
    depth = 0
    try:
        for token in tokenize.generate_tokens(io.StringIO(wrapped_text).readline):
            if token.type == tokenize.COMMENT:
                has_comment = True
            elif token.type == tokenize.STRING and token.start[0] != token.end[0]:
                has_multiline_string = True
            elif token.type == tokenize.OP:
                if token.string in OPENING_BRACKETS:
                    depth += 1
                elif token.string in CLOSING_BRACKETS:
                    depth -= 1
                elif token.string == "," and depth == 1:
                    comma_offsets.append(wrapped_map.line_starts[token.start[0] - 1] + token.start[1] - 1)
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return None

    boundaries = [-1] + comma_offsets + [len(inner_text)]
    spans: List[Tuple[int, int]] = []
    for position in range(len(boundaries) - 1):
        piece_start = boundaries[position] + 1
        piece_end = boundaries[position + 1]
        piece_text = inner_text[piece_start:piece_end]
        if not piece_text.strip():
            continue
        leading_blanks = len(piece_text) - len(piece_text.lstrip())
        trailing_blanks = len(piece_text) - len(piece_text.rstrip())
        spans.append((piece_start + leading_blanks, piece_end - trailing_blanks))
    return spans, has_comment, has_multiline_string


def _argument_nodes(node: ast.AST) -> List[ast.AST]:
    if isinstance(node, ast.Call):
        keyword_values = [keyword.value for keyword in node.keywords]
        return list(node.args) + keyword_values
    return []


def _number_of_elements(node: ast.AST) -> int:
    if isinstance(node, ast.Call):
        return len(node.args) + len(node.keywords)
    if isinstance(node, ast.Dict):
        return len(node.keys)
    return len(node.elts)  # type: ignore[attr-defined]


def _contains_a_call(nodes: List[ast.AST]) -> bool:
    for node in nodes:
        for child in ast.walk(node):
            if isinstance(child, ast.Call):
                return True
    return False


def _delimiters_of(node: ast.AST, source_map: SourceMap) -> Optional[Tuple[int, int]]:
    """Offsets of the opening and the closing bracket of a call or a collection, or None when the node is not one."""
    node_start = source_map.offset_of(node.lineno, node.col_offset)  # type: ignore[attr-defined]
    node_end = source_map.offset_of(
        node.end_lineno,
        node.end_col_offset,
    )  # type: ignore[attr-defined]
    text = source_map.text
    if isinstance(node, ast.Call):
        function_end = source_map.offset_of(
            node.func.end_lineno,
            node.func.end_col_offset,
        )  # type: ignore[attr-defined]
        open_offset = text.find("(", function_end)
        if open_offset == -1 or open_offset >= node_end:
            return None
        return open_offset, node_end - 1
    if isinstance(node, ast.List) and text[node_start] == "[":
        return node_start, node_end - 1
    if isinstance(node, (ast.Set, ast.Dict)) and text[node_start] == "{":
        return node_start, node_end - 1
    if isinstance(node, ast.Tuple) and node.elts and text[node_start] == "(":
        first_element = node.elts[0]
        first_start = source_map.offset_of(
            first_element.lineno,
            first_element.col_offset,
        )  # type: ignore[attr-defined]
        if first_start > node_start and text[node_end - 1] == ")":
            return node_start, node_end - 1
    return None


def crowded_nodes_in(source: str) -> List[CrowdedNode]:
    tree = ast.parse(source)
    source_map = SourceMap(source)
    inside_formatted_strings = _nodes_inside_formatted_strings(tree)
    crowded: List[CrowdedNode] = []
    for node in ast.walk(tree):
        if id(node) in inside_formatted_strings:
            continue
        if not isinstance(node, (ast.Call, ast.List, ast.Set, ast.Dict, ast.Tuple)):
            continue
        delimiters = _delimiters_of(node, source_map)
        if delimiters is None:
            continue
        open_offset, close_offset = delimiters
        inner_text = source[open_offset + 1 : close_offset]
        split_result = _split_at_top_level_commas(inner_text)
        if split_result is None:
            continue
        inner_spans, has_comment, has_multiline_string = split_result
        if len(inner_spans) < 2 or len(inner_spans) != _number_of_elements(node):
            continue

        piece_spans = tuple((
            open_offset + 1 + start,
            open_offset + 1 + end,
        ) for start, end in inner_spans)
        open_line = source_map.line_of(open_offset)
        close_line = source_map.line_of(close_offset)
        piece_start_lines = [source_map.line_of(start) for start, _ in piece_spans]
        last_piece_end_line = source_map.line_of(piece_spans[-1][1] - 1)

        reason = ""
        if open_line == close_line:
            line_length = len(source_map.line_text(open_line))
            if _contains_a_call(_argument_nodes(node)):
                reason = "an argument is a call, so each argument goes on its own line"
            elif line_length > MAXIMUM_LENGTH_OF_A_PACKED_LINE:
                reason = f"a line of {line_length} characters: put each element on its own line"
        else:
            shares_a_line = len(set(piece_start_lines)) < len(piece_start_lines)
            if shares_a_line or piece_start_lines[0] == open_line or close_line == last_piece_end_line:
                reason = "elements share a line or the brackets hug them: put each element on its own line"
        if not reason:
            continue

        is_fixable = not has_comment and not has_multiline_string
        crowded.append(CrowdedNode(
            open_line,
            reason,
            open_offset,
            close_offset,
            piece_spans,
            is_fixable,
        ))
    return crowded


def _shifted_piece_text(piece_text: str, change_in_indentation: int) -> str:
    lines = piece_text.split("\n")
    shifted_lines = [lines[0]]
    for continuation_line in lines[1:]:
        if not continuation_line.strip():
            shifted_lines.append(continuation_line)
        elif change_in_indentation >= 0:
            shifted_lines.append(" " * change_in_indentation + continuation_line)
        else:
            blanks_to_remove = min(
                -change_in_indentation,
                len(continuation_line) - len(continuation_line.lstrip(" ")),
            )
            shifted_lines.append(continuation_line[blanks_to_remove:])
    return "\n".join(shifted_lines)


def _spread_text(source: str, crowded_node: CrowdedNode, source_map: SourceMap) -> str:
    open_line = source_map.line_of(crowded_node.open_offset)
    base_indentation = source_map.indentation_of(open_line)
    element_indentation = base_indentation + INDENTATION
    spread_lines: List[str] = []
    for start, end in crowded_node.piece_spans:
        piece_text = source[start:end]
        start_line_indentation = len(source_map.indentation_of(source_map.line_of(start)))
        change_in_indentation = len(element_indentation) - start_line_indentation
        if "\n" in piece_text:
            piece_text = _shifted_piece_text(piece_text, change_in_indentation)
        spread_lines.append(element_indentation + piece_text + ",")
    return "\n" + "\n".join(spread_lines) + "\n" + base_indentation


def _outermost_fixable_nodes(crowded: List[CrowdedNode]) -> List[CrowdedNode]:
    fixable = [node for node in crowded if node.is_fixable]
    fixable.sort(key=_start_then_widest)
    chosen: List[CrowdedNode] = []
    end_of_last_chosen = -1
    for node in fixable:
        if node.open_offset > end_of_last_chosen:
            chosen.append(node)
            end_of_last_chosen = node.close_offset
    return chosen


def _start_then_widest(node: CrowdedNode) -> Tuple[int, int]:
    return node.open_offset, -node.close_offset


def spread_one_pass(source: str) -> str:
    crowded = crowded_nodes_in(source)
    chosen = _outermost_fixable_nodes(crowded)
    if not chosen:
        return source
    source_map = SourceMap(source)
    rewritten = source
    for node in reversed(chosen):
        new_inner_text = _spread_text(source, node, source_map)
        rewritten = rewritten[: node.open_offset + 1] + new_inner_text + rewritten[node.close_offset :]
    return rewritten


def spread(source: str) -> str:
    """The source with every fixable crowded call or collection spread one element per line; the original when the tree would change."""
    original_dump = ast.dump(ast.parse(source))
    current = source
    for _ in range(MAXIMUM_NUMBER_OF_PASSES):
        following = spread_one_pass(current)
        if following == current:
            break
        current = following
    try:
        same_tree = ast.dump(ast.parse(current)) == original_dump
    except SyntaxError:
        same_tree = False
    return current if same_tree else source


def problems_in(source: str) -> List[Tuple[int, str, str]]:
    return [(node.line, "crowded call", node.reason) for node in crowded_nodes_in(source)]


def python_files(paths: List[str]) -> List[str]:
    files: List[str] = []
    for path in paths:
        if os.path.isfile(path):
            files.append(path)
            continue
        for folder, _, names in os.walk(path):
            if "__pycache__" in folder:
                continue
            for name in sorted(names):
                if name.endswith(".py"):
                    files.append(os.path.join(folder, name))
    return sorted(files)


def main(arguments: List[str]) -> int:
    should_write = "--write" in arguments
    paths = [argument for argument in arguments if argument != "--write"]
    changed_files = 0
    left_alone: Dict[str, int] = {}
    for path in python_files(paths or ["engine", "session_runtime", "client_connection"]):
        with open(path, encoding="utf-8", newline="") as handle:
            original = handle.read()
        uses_windows_line_ends = "\r\n" in original
        normalized = original.replace("\r\n", "\n")
        spread_text = spread(normalized)
        remaining = len(crowded_nodes_in(spread_text))
        if remaining:
            left_alone[path] = remaining
        if spread_text == normalized:
            continue
        changed_files += 1
        if should_write:
            final_text = spread_text
            if uses_windows_line_ends:
                final_text = spread_text.replace(
                    "\n",
                    "\r\n",
                )
            with open(path, "w", encoding="utf-8", newline="") as handle:
                handle.write(final_text)
    print(f"{changed_files} file(s) {'rewritten' if should_write else 'to rewrite'}")
    for path, remaining in left_alone.items():
        print(f"{path}: {remaining} crowded node(s) left (a comment, a string on several lines, or a tree that would change)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
