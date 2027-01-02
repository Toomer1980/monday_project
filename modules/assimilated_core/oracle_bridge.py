from multiprocessing import Manager

class QuantumOracle:
    def __init__(self):
        self.manager = Manager()
        self.state_cache = self.manager.dict()

    def set_val(self, key, value):
        self.state_cache[key] = value

    def get_val(self, key):
        return self.state_cache.get(key, None)

# Initialize global high-speed state
quantum_oracle = QuantumOracle()
