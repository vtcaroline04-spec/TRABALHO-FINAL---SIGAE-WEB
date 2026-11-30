"""Heap binário mínimo indexado (implementação própria, sem heapq).

Cada item tem um identificador; uma TabelaHash guarda ID -> posição no vetor.
Isso permite remover/atualizar um item arbitrário em O(log n), necessário para
cancelamento, reclassificação e mudança de disponibilidade de médicos.
"""
from .tabela_hash import TabelaHash


class HeapMinIndexado:
    def __init__(self, chave, ident):
        self._chave = chave      # item -> chave comparável (tupla)
        self._ident = ident      # item -> identificador único
        self._v = []
        self._pos = TabelaHash()

    def __len__(self):
        return len(self._v)

    def __contains__(self, ident):
        return ident in self._pos

    def topo(self):
        return self._v[0] if self._v else None

    def inserir(self, item):
        """O(log n)."""
        ident = self._ident(item)
        if ident in self._pos:
            raise ValueError("item duplicado no heap")
        self._v.append(item)
        self._pos.put(ident, len(self._v) - 1)
        self._subir(len(self._v) - 1)

    def extrair(self):
        """Remove e devolve o menor. O(log n)."""
        if not self._v:
            return None
        return self._remover_em(0)

    def remover(self, ident):
        """Remove item arbitrário pelo ID. O(log n)."""
        if ident not in self._pos:
            raise KeyError(ident)
        return self._remover_em(self._pos.get(ident))

    def atualizar(self, item):
        """Reposiciona um item cuja chave mudou. O(log n)."""
        i = self._pos.get(self._ident(item))
        if i is None:
            raise KeyError(self._ident(item))
        i = self._subir(i)
        self._descer(i)

    def em_ordem(self):
        """Itens em ordem crescente de chave (copia o heap e extrai tudo). O(n log n)."""
        copia = HeapMinIndexado(self._chave, self._ident)
        copia._v = list(self._v)
        for i, it in enumerate(copia._v):
            copia._pos.put(self._ident(it), i)
        saida = []
        while len(copia):
            saida.append(copia.extrair())
        return saida

    # ---- internos ----
    def _remover_em(self, i):
        item = self._v[i]
        ultimo = self._v.pop()
        self._pos.remove(self._ident(item))
        if i < len(self._v):
            self._v[i] = ultimo
            self._pos.put(self._ident(ultimo), i)
            i = self._subir(i)
            self._descer(i)
        return item

    def _menor(self, i, j):
        return self._chave(self._v[i]) < self._chave(self._v[j])

    def _trocar(self, i, j):
        self._v[i], self._v[j] = self._v[j], self._v[i]
        self._pos.put(self._ident(self._v[i]), i)
        self._pos.put(self._ident(self._v[j]), j)

    def _subir(self, i):
        while i > 0:
            pai = (i - 1) // 2
            if self._menor(i, pai):
                self._trocar(i, pai)
                i = pai
            else:
                break
        return i

    def _descer(self, i):
        n = len(self._v)
        while True:
            e, d, m = 2 * i + 1, 2 * i + 2, i
            if e < n and self._menor(e, m):
                m = e
            if d < n and self._menor(d, m):
                m = d
            if m == i:
                return
            self._trocar(i, m)
            i = m
