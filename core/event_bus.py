class EventBus:
    """Обмен событиями между плагинами."""

    def __init__(self):
        self.handlers = {}

    def on(self, event, handler):
        self.handlers.setdefault(event, []).append(handler)

    def emit(self, event, data=None):
        for handler in self.handlers.get(event, []):
            try:
                handler(data)
            except Exception as error:
                print(f"[EventBus] Ошибка: {error}")