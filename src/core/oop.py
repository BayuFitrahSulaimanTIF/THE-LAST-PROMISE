from abc import ABC, abstractmethod

class AbstractGameObject(ABC):

    created_count = 0
    destroyed_count = 0

    def __init__(self, x=0, y=0):
        self._x = float(x)
        self._y = float(y)
        self._destroyed = False
        AbstractGameObject.created_count += 1

    @property
    def x(self):
        return self._x

    @x.setter
    def x(self, value):
        self._x = float(value)

    @property
    def y(self):
        return self._y

    @y.setter
    def y(self, value):
        self._y = float(value)

    @property
    def destroyed(self):
        return self._destroyed

    @abstractmethod
    def update(self, dt):
        raise NotImplementedError

    @abstractmethod
    def draw(self, surface):
        raise NotImplementedError

    def __del__(self):
        self._destroyed = True
        AbstractGameObject.destroyed_count += 1

class HealthMixin:

    def init_health(self, max_hp):
        self._max_hp = max(1, int(max_hp))
        self._hp = self._max_hp

    @property
    def hp(self):
        return self._hp

    @hp.setter
    def hp(self, value):
        self._hp = max(0, min(int(value), int(self.max_hp)))

    @property
    def max_hp(self):
        return self._max_hp

    @max_hp.setter
    def max_hp(self, value):
        self._max_hp = max(1, int(value))
        self._hp = min(getattr(self, "_hp", self._max_hp), self._max_hp)

class EnergyMixin:

    def init_energy(self, max_energy):
        self._max_energy = max(1, int(max_energy))
        self._energy = self._max_energy

    @property
    def energy(self):
        return self._energy

    @energy.setter
    def energy(self, value):
        self._energy = max(0, min(float(value), float(self.max_energy)))

    @property
    def max_energy(self):
        return self._max_energy

    @max_energy.setter
    def max_energy(self, value):
        self._max_energy = max(1, int(value))
        self._energy = min(getattr(self, "_energy", self._max_energy), self._max_energy)

class InventoryMixin:

    def init_inventory(self):
        self._inventory = []

    @property
    def inventory(self):
        return self._inventory

    @inventory.setter
    def inventory(self, items):
        self._inventory = list(items) if items is not None else []
