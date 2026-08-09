import threading

class SingletonMeta(type):
    _instances = {}
    _lock = threading.Lock()

    def __call__(cls, *args, **kwargs):
        with cls._lock:
            if cls in cls._instances:
                return cls._instances[cls]
            instance = super().__call__(*args, **kwargs)
            cls._instances[cls] = instance
            return instance