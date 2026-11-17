from domain.base_objects._shared.value_objects.text_list import TextList


class RequiredServers(TextList):
    """schema: mcp_routing.required_servers. The names of the MCP servers a request needs; may be empty. A name is never blank.

    The schema lists two names (`filesystem`, `system_internal`), left over from before the servers of `mcps/` existed. The valid names are
    the configuration's and change with it, so the domain does not hold them as an enum.
    """
    label = "Required servers"
