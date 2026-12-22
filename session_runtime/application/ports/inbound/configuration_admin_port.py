from abc import ABC, abstractmethod

from session_runtime.application.dtos.inbound.configuration.admin_answer_dto import AdminAnswerDTO


# Used by: `client_link()`, `new_admin_link()`, `ConfigurationAdminService`, `ConfigurationAdminLinkAdapter`.
# Path: composition_root/containers/session_runtime/client_link_container.py, composition_root/dependencies/session_runtime/client_link_dependencies.py,
# session_runtime/application/runtime/configuration/configuration_admin_service.py,
# session_runtime/infrastructure/inbound/client_link/routes/configuration_admin_adapter.py
# Used for: What the client calls to change what the agent is made of while it runs (the admin door): add or replace a definition, remove one, read one, list a
# kind, and ask for a reload of the files.
class ConfigurationAdminPort(ABC):
    """What the client calls to change what the agent is made of while it runs (the admin door): add or replace a definition, remove one, read one, list a kind, and ask for a
    reload of the files. A definition that does not validate changes nothing and the answer says why. A definition belongs to a pack (`pack`, ADR-025; the price list to none): the
    answer is `PACK_NOT_FOUND` for a pack that does not exist and `PACK_READ_ONLY` for a write to one that cannot be written."""

    @abstractmethod
    def upsert_definition(self, kind: str, name: str, content: object, create_only: bool = False, pack: str = "") -> AdminAnswerDTO:
        """Adds or replaces a definition; with `create_only` it is refused (`DEFINITION_EXISTS`, nothing changes) when one of that name already exists."""
        raise NotImplementedError

    @abstractmethod
    def remove_definition(self, kind: str, name: str, pack: str = "") -> AdminAnswerDTO:
        raise NotImplementedError

    @abstractmethod
    def read_definition(self, kind: str, name: str, pack: str = "") -> AdminAnswerDTO:
        raise NotImplementedError

    @abstractmethod
    def list_definitions(self, kind: str, pack: str = "") -> AdminAnswerDTO:
        raise NotImplementedError

    @abstractmethod
    def dependents_of(self, kind: str, name: str, pack: str = "") -> AdminAnswerDTO:
        """The definitions that use this one, as `<kind>/<name>` in `names`."""
        raise NotImplementedError

    @abstractmethod
    def reload_configuration(self) -> AdminAnswerDTO:
        raise NotImplementedError
