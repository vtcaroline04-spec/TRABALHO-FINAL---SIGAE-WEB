"""Lista encadeada simples e pilha (implementações próprias)."""


class _No:
    __slots__ = ("valor", "prox")

    def __init__(self, valor, prox=None):
        self.valor, self.prox = valor, prox


class ListaEncadeada:
    """Inserção no início O(1) -> percorrer devolve do mais novo para o mais antigo."""

    def __init__(self):
        self._cabeca = None
        self._n = 0

    def __len__(self):
        return self._n

    def inserir_inicio(self, valor):
        self._cabeca = _No(valor, self._cabeca)
        self._n += 1

    def __iter__(self):
        n = self._cabeca
        while n:
            yield n.valor
            n = n.prox


class Pilha:
    """LIFO: usada para desfazer a última chamada. push/pop/topo em O(1)."""

    def __init__(self):
        self._topo = None
        self._n = 0

    def __len__(self):
        return self._n

    def empilhar(self, valor):
        self._topo = _No(valor, self._topo)
        self._n += 1

    def desempilhar(self):
        if self._topo is None:
            return None
        v = self._topo.valor
        self._topo = self._topo.prox
        self._n -= 1
        return v

    def topo(self):
        return None if self._topo is None else self._topo.valor
