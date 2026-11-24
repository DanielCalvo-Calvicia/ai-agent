SUPPORTED_SCHEMA_VERSIONS = (1,)


# Used by: `ConfigLoader`; the tests also use it.
# Path: engine/application/services/files/config_loader.py
# Used for: A file of the configuration says which version of its format it is written in (`schema_version`, a whole number), and only the supported ones are
# read.
class SchemaVersionCheck:
    """A file of the configuration says which version of its format it is written in (`schema_version`, a whole number), and only the supported ones are read. It was
    `_version_problem` of `config_snapshot.py`; the messages are the same."""

    def problem(self, kind: str, name: str, configuration: dict) -> str:
        """What is wrong with the version of one file, or an empty text when it is fine."""
        version = configuration.get("schema_version")
        if isinstance(version, bool) or not isinstance(version, int):
            return f"{kind}/{name}.json has no integer schema_version"
        if version not in SUPPORTED_SCHEMA_VERSIONS:
            supported = ", ".join(str(number) for number in SUPPORTED_SCHEMA_VERSIONS)
            return f"{kind}/{name}.json: schema_version {version} is not supported (supported: {supported})"
        return ""
