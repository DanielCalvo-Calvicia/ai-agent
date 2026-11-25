from abc import ABC, abstractmethod

from session_runtime.application.dtos.inbound.configuration.admin_answer_dto import AdminAnswerDTO


class ConfigurationAdminPort(ABC):
    """What the client (the admin routes) asks of the session runtime to change what the agent is made of while it runs."""

    @abstractmethod
    def upsert_definition(self, kind: str, name: str, content: object) -> AdminAnswerDTO:
        raise NotImplementedError

    @abstractmethod
    def remove_definition(self, kind: str, name: str) -> AdminAnswerDTO:
        raise NotImplementedError

    @abstractmethod
    def read_definition(self, kind: str, name: str) -> AdminAnswerDTO:
        raise NotImplementedError

    @abstractmethod
    def list_definitions(self, kind: str) -> AdminAnswerDTO:
        raise NotImplementedError

    @abstractmethod
    def reload_configuration(self) -> AdminAnswerDTO:
        raise NotImplementedError
