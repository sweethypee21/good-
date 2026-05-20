class PermanentJobError(Exception):
    """Исключение для фатальных ошибок задачи"""
    def __init__(self, message: str):
        self.message = message
        super().__init__(self.message)