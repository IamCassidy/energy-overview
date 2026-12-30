class EnergyError(Exception):
    """Basisklasse für fachliche Fehler."""


class NotFoundError(EnergyError):
    pass


class DuplicateError(EnergyError):
    pass


class ReadingError(EnergyError):
    pass
