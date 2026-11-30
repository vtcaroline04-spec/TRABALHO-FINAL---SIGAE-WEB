"""Árvore AVL (árvore binária de busca auto-balanceada), implementação própria.

Usada para a ordem cronológica de chegada: chave = (horário_chegada, id).
Aceita inserção fora de ordem e remoção em O(log n); percurso em-ordem = ordem cronológica.
"""


class _No:
    __slots__ = ("chave", "valor", "esq", "dir", "altura")

    def __init__(self, chave, valor):
        self.chave, self.valor = chave, valor
        self.esq = self.dir = None
        self.altura = 1


def _h(n):
    return n.altura if n else 0


def _atualiza(n):
    n.altura = 1 + max(_h(n.esq), _h(n.dir))


def _fb(n):
    return _h(n.esq) - _h(n.dir)


def _rot_dir(y):
    x = y.esq
    y.esq, x.dir = x.dir, y
    _atualiza(y)
    _atualiza(x)
    return x


def _rot_esq(x):
    y = x.dir
    x.dir, y.esq = y.esq, x
    _atualiza(x)
    _atualiza(y)
    return y


def _balancear(n):
    _atualiza(n)
    fb = _fb(n)
    if fb > 1:
        if _fb(n.esq) < 0:
            n.esq = _rot_esq(n.esq)
        return _rot_dir(n)
    if fb < -1:
        if _fb(n.dir) > 0:
            n.dir = _rot_dir(n.dir)
        return _rot_esq(n)
    return n


class ArvoreAVL:
    def __init__(self):
        self._raiz = None
        self._n = 0

    def __len__(self):
        return self._n

    def altura(self):
        return _h(self._raiz)

    def inserir(self, chave, valor):
        """O(log n) no pior caso."""
        self._raiz = self._ins(self._raiz, chave, valor)
        self._n += 1

    def _ins(self, no, chave, valor):
        if no is None:
            return _No(chave, valor)
        if chave < no.chave:
            no.esq = self._ins(no.esq, chave, valor)
        elif chave > no.chave:
            no.dir = self._ins(no.dir, chave, valor)
        else:
            raise ValueError("chave duplicada")
        return _balancear(no)

    def buscar(self, chave):
        n = self._raiz
        while n:
            if chave == n.chave:
                return n.valor
            n = n.esq if chave < n.chave else n.dir
        return None

    def remover(self, chave):
        """O(log n) no pior caso. KeyError se a chave não existir."""
        self._raiz = self._rem(self._raiz, chave)
        self._n -= 1

    def _rem(self, no, chave):
        if no is None:
            raise KeyError(chave)
        if chave < no.chave:
            no.esq = self._rem(no.esq, chave)
        elif chave > no.chave:
            no.dir = self._rem(no.dir, chave)
        else:
            if no.esq is None:
                return no.dir
            if no.dir is None:
                return no.esq
            suc = no.dir
            while suc.esq:
                suc = suc.esq
            no.chave, no.valor = suc.chave, suc.valor
            no.dir = self._rem(no.dir, suc.chave)
        return _balancear(no)

    def em_ordem(self):
        """Valores em ordem crescente de chave (percurso em-ordem iterativo). O(n)."""
        saida, pilha, n = [], [], self._raiz
        while pilha or n:
            while n:
                pilha.append(n)
                n = n.esq
            n = pilha.pop()
            saida.append(n.valor)
            n = n.dir
        return saida
