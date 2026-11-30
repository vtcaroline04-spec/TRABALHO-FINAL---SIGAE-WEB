import unittest
from servico import (Servico, ErroServico, AGUARDANDO, EM_ATENDIMENTO, CONCLUIDO, CANCELADO,
                     DISPONIVEL, OCUPADO, INDISPONIVEL)


def novo(medicos=3):
    s = Servico(relogio=lambda: 1_000_000)
    for i in range(medicos):
        s.cadastrar_medico(f"Dr. {i+1}", f"CRM-{i+1}")
    return s


class TesteFila(unittest.TestCase):
    def test_risco_prevalece_sobre_chegada(self):
        s = novo(1)
        s.cadastrar_paciente("leve", 5, 100); s.cadastrar_paciente("grave", 1, 900)
        self.assertEqual(s.chamar_proximo()[0].nome, "grave")

    def test_empate_menor_chegada_depois_menor_id(self):
        s = novo()
        s.cadastrar_paciente("A", 3, 500)   # id1
        s.cadastrar_paciente("B", 3, 100)   # id2, chegou antes
        s.cadastrar_paciente("C", 3, 100)   # id3, mesma chegada que B
        self.assertEqual([p.nome for p in s.fila_ordem_chamada()], ["B", "C", "A"])
        self.assertEqual([s.chamar_proximo()[0].nome for _ in range(3)], ["B", "C", "A"])

    def test_insercao_fora_de_ordem_cronologica(self):
        s = novo()
        for n, t in (("t3", 300), ("t1", 100), ("t2", 200)):
            s.cadastrar_paciente(n, 4, t)
        self.assertEqual([p.nome for p in s.fila_ordem_chegada()], ["t1", "t2", "t3"])

    def test_reclassificacao_sem_duplicar(self):
        s = novo()
        a = s.cadastrar_paciente("A", 5, 100); s.cadastrar_paciente("B", 3, 200)
        s.reclassificar(a.id, 1)
        self.assertEqual([p.nome for p in s.fila_ordem_chamada()], ["A", "B"])
        self.assertEqual(len(s.fila), 2); self.assertEqual(len(s.chegadas), 2)
        self.assertEqual(len(s.pacientes), 2)
        s.chamar_proximo()
        with self.assertRaises(ErroServico):
            s.reclassificar(a.id, 2)            # já em atendimento

    def test_cancelar_aguardando_remove_das_estruturas(self):
        s = novo(); a = s.cadastrar_paciente("A", 3, 100)
        s.cancelar_paciente(a.id)
        self.assertEqual((len(s.fila), len(s.chegadas)), (0, 0)); self.assertEqual(a.situacao, CANCELADO)
        with self.assertRaises(ErroServico): s.chamar_proximo()

    def test_validacoes(self):
        s = novo()
        for nome, risco in (("", 3), ("x", 0), ("x", 6), ("x", "3"), ("x", True)):
            with self.assertRaises(ErroServico): s.cadastrar_paciente(nome, risco)
        with self.assertRaises(ErroServico): s.buscar_paciente(99)

    def test_busca_por_id(self):
        s = novo()
        ps = [s.cadastrar_paciente(f"p{i}", 3, i) for i in range(1, 300)]
        self.assertIs(s.buscar_paciente(150), ps[149])


class TesteMedicos(unittest.TestCase):
    def test_menor_numero_de_consultas_concluidas(self):
        s = novo(2)
        for i in range(4): s.cadastrar_paciente(f"p{i}", 3, i)
        p1, m1 = s.chamar_proximo(); s.concluir(p1.id)       # m1 = 1 consulta
        p2, m2 = s.chamar_proximo()
        self.assertNotEqual(m1.id, m2.id)                    # o outro (0 consultas) é escolhido

    def test_desempate_mais_tempo_sem_receber_depois_menor_id(self):
        s = novo(3)
        for i in range(6): s.cadastrar_paciente(f"p{i}", 3, i)
        c = [s.chamar_proximo() for _ in range(3)]
        self.assertEqual([m.id for _, m in c], [1, 2, 3])    # todos 0 -> menor ID
        for p, _ in (c[1], c[0], c[2]): s.concluir(p.id)     # conclui fora de ordem
        # todos com 1 consulta; quem recebeu há mais tempo (ID 1) vem primeiro
        self.assertEqual([s.chamar_proximo()[1].id for _ in range(3)], [1, 2, 3])

    def test_medico_ocupado_nao_recebe_outro(self):
        s = novo(1)
        s.cadastrar_paciente("a", 3, 1); s.cadastrar_paciente("b", 3, 2)
        s.chamar_proximo()
        with self.assertRaises(ErroServico): s.chamar_proximo()

    def test_sem_medico_nao_remove_paciente_da_fila(self):
        s = novo(0); s.cadastrar_paciente("a", 1, 1)
        with self.assertRaises(ErroServico): s.chamar_proximo()
        self.assertEqual((len(s.fila), len(s.chegadas)), (1, 1))
        self.assertEqual(s.buscar_paciente(1).situacao, AGUARDANDO)

    def test_contador_so_sobe_na_conclusao(self):
        s = novo(1); p = s.cadastrar_paciente("a", 3, 1)
        _, m = s.chamar_proximo(); self.assertEqual(m.concluidas, 0)
        s.concluir(p.id); self.assertEqual(m.concluidas, 1)
        with self.assertRaises(ErroServico): s.concluir(p.id)

    def test_cancelar_em_atendimento_nao_conta_e_libera(self):
        s = novo(1); p = s.cadastrar_paciente("a", 3, 1)
        _, m = s.chamar_proximo(); s.cancelar_paciente(p.id)
        self.assertEqual((m.concluidas, m.situacao), (0, DISPONIVEL)); self.assertEqual(len(s.livres), 1)

    def test_disponibilidade(self):
        s = novo(2); s.cadastrar_paciente("a", 3, 1)
        s.definir_disponibilidade(1, False)                  # médico 1 sai de escala
        _, m = s.chamar_proximo(); self.assertEqual(m.id, 2)
        with self.assertRaises(ErroServico): s.definir_disponibilidade(2, False)   # ocupado
        s.definir_disponibilidade(1, True); self.assertEqual(len(s.livres), 1)
        self.assertEqual(s.medicos.get(1).situacao, DISPONIVEL)

    def test_atendimento_simultaneo(self):
        s = novo(3)
        for i in range(3): s.cadastrar_paciente(f"p{i}", 3, i)
        for _ in range(3): s.chamar_proximo()
        self.assertEqual(s.painel()["pacientes"][EM_ATENDIMENTO], 3)
        self.assertEqual(s.painel()["medicos"][OCUPADO], 3)


class TesteDesfazer(unittest.TestCase):
    def test_desfazer_chamada_restaura_tudo(self):
        s = novo(1)
        a = s.cadastrar_paciente("a", 2, 100); s.cadastrar_paciente("b", 3, 50)
        _, m = s.chamar_proximo()
        s.desfazer_chamada()
        self.assertEqual((a.situacao, m.situacao, m.concluidas, m.ultima_atribuicao), (AGUARDANDO, DISPONIVEL, 0, 0))
        self.assertEqual([p.nome for p in s.fila_ordem_chamada()], ["a", "b"])
        self.assertEqual([p.nome for p in s.fila_ordem_chegada()], ["b", "a"])
        with self.assertRaises(ErroServico): s.desfazer_chamada()

    def test_desfazer_ignora_chamadas_ja_concluidas(self):
        s = novo(2)
        for i in range(2): s.cadastrar_paciente(f"p{i}", 3, i)
        p1, _ = s.chamar_proximo(); p2, _ = s.chamar_proximo()
        s.concluir(p2.id)
        s.desfazer_chamada()                                  # pula p2 (concluído) e desfaz p1
        self.assertEqual(p1.situacao, AGUARDANDO); self.assertEqual(p2.situacao, CONCLUIDO)


class TesteHistorico(unittest.TestCase):
    def test_historico_mais_recente_primeiro(self):
        s = novo(1); p = s.cadastrar_paciente("a", 3, 1); s.chamar_proximo(); s.concluir(p.id)
        ev = [e["evento"] for e in s.historico_lista(p.id)]
        self.assertEqual(ev, ["conclusao", "chamada", "chegada"])


if __name__ == "__main__":
    unittest.main()
