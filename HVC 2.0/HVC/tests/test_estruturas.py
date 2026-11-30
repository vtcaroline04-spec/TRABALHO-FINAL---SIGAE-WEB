import math, random, unittest
from estruturas.tabela_hash import TabelaHash
from estruturas.heap import HeapMinIndexado
from estruturas.avl import ArvoreAVL
from estruturas.listas import ListaEncadeada, Pilha


class TesteTabelaHash(unittest.TestCase):
    def test_inserir_buscar_remover_e_redimensionar(self):
        t = TabelaHash(4)
        for i in range(1, 2001):
            self.assertTrue(t.put(i, i * 2))
        self.assertEqual(len(t), 2000)
        self.assertTrue(all(t.get(i) == i * 2 for i in range(1, 2001)))
        self.assertFalse(t.put(10, "novo"))           # atualização, não duplica
        self.assertEqual(t.get(10), "novo")
        self.assertEqual(t.remove(10), "novo")
        self.assertNotIn(10, t)
        with self.assertRaises(KeyError):
            t.remove(10)
        self.assertEqual(len(list(t.valores())), 1999)

    def test_colisoes(self):
        t = TabelaHash(1)  # força todas as chaves no mesmo balde (até redimensionar)
        for k in ("a", "b", "c", "d"):
            t.put(k, k.upper())
        self.assertEqual([t.get(k) for k in "abcd"], list("ABCD"))
        t.remove("b")
        self.assertEqual(t.get("c"), "C")


class Item:
    def __init__(self, i, c): self.i, self.c = i, c


class TesteHeap(unittest.TestCase):
    def novo(self):
        return HeapMinIndexado(lambda x: x.c, lambda x: x.i)

    def test_ordem_e_remocao_arbitraria(self):
        random.seed(1)
        h, itens = self.novo(), []
        for i in range(500):
            it = Item(i, random.randint(0, 50)); itens.append(it); h.inserir(it)
        for it in itens[::3]:
            h.remover(it.i)
        restantes = [it for k, it in enumerate(itens) if k % 3]
        saida = [h.extrair().c for _ in range(len(h))]
        self.assertEqual(saida, sorted(it.c for it in restantes))

    def test_atualizar_chave(self):
        h = self.novo(); a, b = Item(1, 5), Item(2, 9); h.inserir(a); h.inserir(b)
        b.c = 1; h.atualizar(b)
        self.assertIs(h.topo(), b)
        self.assertEqual([x.i for x in h.em_ordem()], [2, 1])
        self.assertEqual(len(h), 2)                   # em_ordem não consome

    def test_duplicado(self):
        h = self.novo(); h.inserir(Item(1, 1))
        with self.assertRaises(ValueError):
            h.inserir(Item(1, 2))


class TesteAVL(unittest.TestCase):
    def test_balanceamento_e_ordem(self):
        a = ArvoreAVL()
        for i in range(1, 1025):                      # pior caso para  (ARVORE BINARIA DE BUSCA) simples (ordenado)
            a.inserir(i, i)
        self.assertLessEqual(a.altura(), 1.45 * math.log2(1025))
        self.assertEqual(a.em_ordem(), list(range(1, 1025)))

    def test_fora_de_ordem_e_remocao(self):
        a = ArvoreAVL(); chaves = list(range(200)); random.Random(3).shuffle(chaves)
        for k in chaves: a.inserir(k, k)
        for k in range(0, 200, 2): a.remover(k)
        self.assertEqual(a.em_ordem(), list(range(1, 200, 2)))
        self.assertLessEqual(a.altura(), 1.45 * math.log2(101) + 1)
        with self.assertRaises(KeyError): a.remover(0)
        with self.assertRaises(ValueError): a.inserir(1, 1)


class TesteListas(unittest.TestCase):
    def test_pilha_lifo(self):
        p = Pilha(); [p.empilhar(i) for i in range(3)]
        self.assertEqual([p.desempilhar() for _ in range(4)], [2, 1, 0, None])

    def test_lista_mais_recente_primeiro(self):
        l = ListaEncadeada(); [l.inserir_inicio(i) for i in range(3)]
        self.assertEqual(list(l), [2, 1, 0]); self.assertEqual(len(l), 3)


if __name__ == "__main__":
    unittest.main()
