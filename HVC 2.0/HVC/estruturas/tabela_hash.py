"""Tabela hash com encadeamento separado (implementação própria).

Usada para: índice de pacientes por ID, índice de médicos por ID e mapa
"ID -> posição" dentro dos heaps. Não usa dict/set do Python como armazenamento.
"""


class _Entrada:
    __slots__ = ("chave", "valor", "prox")

    def __init__(self, chave, valor, prox):
        self.chave = chave
        self.valor = valor
        self.prox = prox


class TabelaHash:
    FATOR_CARGA_MAX = 0.75

    def __init__(self, capacidade=16):
        self._capacidade = capacidade
        self._baldes = [None] * capacidade
        self._tamanho = 0

    @staticmethod
    def _hash(chave):
        if isinstance(chave, int):
            return (chave * 2654435761) & 0xFFFFFFFF  # hash multiplicativo (Knuth)
        h = 5381
        for ch in str(chave):
            h = (h * 33 + ord(ch)) & 0xFFFFFFFF  # djb2
        return h

    def _indice(self, chave):
        return self._hash(chave) % self._capacidade

    def __len__(self):
        return self._tamanho

    def __contains__(self, chave):
        return self._achar(chave) is not None

    def _achar(self, chave):
        e = self._baldes[self._indice(chave)]
        while e is not None:
            if e.chave == chave:
                return e
            e = e.prox
        return None

    def get(self, chave, padrao=None):
        e = self._achar(chave)
        return padrao if e is None else e.valor

    def put(self, chave, valor):
        """Insere ou atualiza. Retorna True se a chave era nova. O(1) esperado."""
        e = self._achar(chave)
        if e is not None:
            e.valor = valor
            return False
        if (self._tamanho + 1) / self._capacidade > self.FATOR_CARGA_MAX:
            self._redimensionar(self._capacidade * 2)
        i = self._indice(chave)
        self._baldes[i] = _Entrada(chave, valor, self._baldes[i])
        self._tamanho += 1
        return True

    def remove(self, chave):
        """Remove e devolve o valor; KeyError se não existir. O(1) esperado."""
        i = self._indice(chave)
        ant, e = None, self._baldes[i]
        while e is not None:
            if e.chave == chave:
                if ant is None:
                    self._baldes[i] = e.prox
                else:
                    ant.prox = e.prox
                self._tamanho -= 1
                return e.valor
            ant, e = e, e.prox
        raise KeyError(chave)

    def _redimensionar(self, nova_cap):
        antigos = self._baldes
        self._capacidade = nova_cap
        self._baldes = [None] * nova_cap
        for e in antigos:
            while e is not None:
                prox = e.prox
                i = self._indice(e.chave)
                e.prox = self._baldes[i]
                self._baldes[i] = e
                e = prox

    def valores(self):
        """Percorre todos os valores (ordem não especificada). O(n + capacidade)."""
        for e in self._baldes:
            while e is not None:
                yield e.valor
                e = e.prox
