# Model catalog notes

> **Dated note 2026-10-28.** The catalog was refreshed on this date (epic T-02, [ADR-012](../decisions/ADR-012-gemini-free-tier-default-no-github-models.md)): `model_catalog.py` lists only ids found in each provider's documentation, with comments for the ones that were removed or are not used. Several ids below are no longer in it.

Notes that used to live as a string inside `old/domain/value_objects/llm_request/model.py`. Ids and providers as the author listed them; not all of them are in the catalog.

| claude-3-5-sonnet-20240620 | Anthropic | reasoning | Claude 3.5 Sonnet |
| claude-3-5-sonnet-20241022 | Anthropic | reasoning | updated Sonnet |
| claude-3-5-haiku-20241022 | Anthropic | fast inference | lightweight Claude |
| claude-3-7-sonnet-20250219 | Anthropic | reasoning | improved reasoning |
| claude-sonnet-4-20250514 | Anthropic | reasoning | Claude 4 Sonnet |
| claude-sonnet-4-5-20250929 | Anthropic | reasoning | updated Sonnet |
| claude-haiku-4-5-20251001 | Anthropic | fast inference | lightweight |
| claude-opus-4-1-20250805 | Anthropic | advanced reasoning | flagship |
| claude-opus-4-5-20251101 | Anthropic | advanced reasoning | updated flagship |

| gemini-2.5-pro | Google | reasoning / coding | large Gemini model |
| gemini-2.5-flash | Google | fast inference | optimized latency |
| gemini-2.5-flash-lite | Google | lightweight inference | cheaper |
| gemini-2.5-pro-grounding-exp | Google | grounded reasoning | experimental |
| gemini-1.5-pro | Google | long-context reasoning | up to ~1M tokens |
| gemini-1.5-flash | Google | fast responses | low latency |
| gemini-1.5-flash-8b | Google | lightweight model | smaller variant |

| gemma-3-27b-it | Google | open model | instruction tuned |
| gemma-3-12b-it | Google | open model | smaller variant |
| gemma-3-4b-it | Google | open model | smallest |

| llama-3.3-70b-instruct | Meta | reasoning | open-source model |
| llama-3.2-90b-vision-instruct | Meta | multimodal | vision support |
| llama-3.2-11b-vision-instruct | Meta | multimodal | smaller vision |
| llama-3.1-405b-instruct | Meta | large reasoning | largest Llama |
| llama-3.1-70b-instruct | Meta | reasoning | common deployment |
| llama-3.1-8b-instruct | Meta | lightweight | small variant |

| mistral-large | Mistral | reasoning | flagship Mistral |
| mistral-medium | Mistral | balanced reasoning | mid tier |
| mistral-small | Mistral | fast inference | cheaper |
| mistral-small-2503 | Mistral | fast inference | updated small |
| mistral-large-2411 | Mistral | reasoning | versioned model |
| open-mistral-nemo | Mistral | open LLM | open weights |

| codestral | Mistral | coding | code-optimized |
| codestral-2501 | Mistral | coding | updated version |

| command-r+ | Cohere | RAG / retrieval | enterprise RAG |
| command-r | Cohere | RAG | lower cost RAG |

| deepseek-chat | DeepSeek | reasoning | chat model |
| deepseek-reasoner | DeepSeek | math reasoning | reasoning model |

| jamba-1.5-large | AI21 | reasoning | MoE architecture |

| grok-code-fast-1 | xAI | coding | optimized for code |
