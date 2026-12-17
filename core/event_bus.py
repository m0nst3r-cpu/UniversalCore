class EventBus:
    """Обмен событиями между плагинами."""

    def __init__(self, logger=None):
        self.handlers = {}
        self.logger = logger

    def on(self, event, handler):
        if not isinstance(event, str) or not event:
            raise ValueError("Имя события должно быть непустой строкой")
        if not callable(handler):
            raise TypeError("Обработчик события должен быть вызываемым")
        self.handlers.setdefault(event, []).append(handler)

    def emit(self, event, data=None):
        # Используем копию списка: подписка во время обработки не меняет текущий проход.
        for handler in list(self.handlers.get(event, [])):
            try:
                handler(data)
            except Exception:
                if self.logger:
                    self.logger.exception("Ошибка обработчика события '%s'", event)
