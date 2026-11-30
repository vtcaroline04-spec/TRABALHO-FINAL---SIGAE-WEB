"""Regras de negócio do HVC (UPA). Usa apenas as estruturas de ./estruturas."""
import time
from datetime import datetime

from estruturas.tabela_hash import TabelaHash
from estruturas.heap import HeapMinIndexado
from estruturas.avl import ArvoreAVL
from estruturas.listas import ListaEncadeada, Pilha

RISCOS = {1: "Emergência", 2: "Muito urgente", 3: "Urgente", 4: "Pouco urgente", 5: "Não urgente"}
AGUARDANDO, EM_ATENDIMENTO, CONCLUIDO, CANCELADO = "aguardando", "em_atendimento", "concluido", "cancelado"
DISPONIVEL, OCUPADO, INDISPONIVEL = "disponivel", "ocupado", "indisponivel"


class ErroServico(Exception):
    def __init__(self, msg, codigo=400):
        super().__init__(msg)
        self.codigo = codigo


class Paciente:
    def __init__(self, pid, nome, chegada, risco):
        self.id, self.nome, self.chegada, self.risco = pid, nome, chegada, risco
        self.situacao = AGUARDANDO
        self.medico_id = None

    def chave_fila(self):          # risco -> menor chegada -> menor ID
        return (self.risco, self.chegada, self.id)

    def chave_chegada(self):       # ordem cronológica
        return (self.chegada, self.id)


class Medico:
    def __init__(self, mid, nome, crm):
        self.id, self.nome, self.crm = mid, nome, crm
        self.situacao = DISPONIVEL
        self.concluidas = 0
        self.ultima_atribuicao = 0     # tick lógico; 0 = nunca recebeu paciente
        self.ultima_atribuicao_hora = None
        self.paciente_id = None

    def chave_carga(self):         # menos consultas -> há mais tempo sem paciente -> menor ID
        return (self.concluidas, self.ultima_atribuicao, self.id)


class Servico:
    def __init__(self, relogio=None):
        self._relogio = relogio or (lambda: int(time.time()))
        self.reiniciar()

    def reiniciar(self):
        self.pacientes = TabelaHash()                                   # ID -> Paciente
        self.medicos = TabelaHash()                                     # ID -> Medico
        self.chegadas = ArvoreAVL()                                     # aguardando, ordem cronológica
        self.fila = HeapMinIndexado(Paciente.chave_fila, lambda p: p.id)   # aguardando, ordem de chamada
        self.livres = HeapMinIndexado(Medico.chave_carga, lambda m: m.id)  # médicos disponíveis
        self.historico = ListaEncadeada()
        self.desfazer = Pilha()
        self._prox_pid = self._prox_mid = 1
        self._tick = 0
        self._seq_hist = 0

    # --------- util------------
    def _log(self, evento, paciente=None, medico=None, detalhe=""):
        self._seq_hist += 1
        self.historico.inserir_inicio({
            "seq": self._seq_hist, "hora": self._relogio(), "evento": evento,
            "paciente_id": paciente.id if paciente else None,
            "paciente": paciente.nome if paciente else None,
            "medico_id": medico.id if medico else None,
            "medico": medico.nome if medico else None, "detalhe": detalhe})

    def _paciente(self, pid):
        p = self.pacientes.get(pid)
        if p is None:
            raise ErroServico(f"Paciente {pid} não encontrado", 404)
        return p

    def _medico(self, mid):
        m = self.medicos.get(mid)
        if m is None:
            raise ErroServico(f"Médico {mid} não encontrado", 404)
        return m

    @staticmethod
    def _valida_risco(risco):
        if not isinstance(risco, int) or isinstance(risco, bool) or risco not in RISCOS:
            raise ErroServico("Risco deve ser um inteiro de 1 (Emergência) a 5 (Não urgente)")

    # ------------- pacientes -----------------
    def cadastrar_paciente(self, nome, risco, chegada=None):
        nome = (nome or "").strip()
        if not nome:
            raise ErroServico("Nome é obrigatório")
        self._valida_risco(risco)
        if chegada is None:
            chegada = self._relogio()
        elif not isinstance(chegada, int) or isinstance(chegada, bool):
            raise ErroServico("Horário de chegada inválido")
        p = Paciente(self._prox_pid, nome, chegada, risco)
        self._prox_pid += 1
        self.pacientes.put(p.id, p)
        self.chegadas.inserir(p.chave_chegada(), p)
        self.fila.inserir(p)
        self._log("chegada", p, detalhe=f"risco {risco} - {RISCOS[risco]}")
        return p

    def reclassificar(self, pid, risco):
        p = self._paciente(pid)
        self._valida_risco(risco)
        if p.situacao != AGUARDANDO:
            raise ErroServico("Só é possível reclassificar paciente aguardando", 409)
        antigo = p.risco
        p.risco = risco                 # mesmo objeto: sem duplicar nem criar órfão
        self.fila.atualizar(p)          # reposiciona no heap, O(log n)
        self._log("reclassificacao", p, detalhe=f"{antigo} -> {risco}")
        return p

    def cancelar_paciente(self, pid):
        p = self._paciente(pid)
        if p.situacao == AGUARDANDO:
            self.fila.remover(p.id)
            self.chegadas.remover(p.chave_chegada())
        elif p.situacao == EM_ATENDIMENTO:
            m = self._medico(p.medico_id)
            self._liberar(m)            # não incrementa o contador do médico
        else:
            raise ErroServico("Paciente já concluído ou cancelado", 409)
        p.situacao, p.medico_id = CANCELADO, None
        self._log("cancelamento", p)
        return p

    # ------------ médicos---------------
    def cadastrar_medico(self, nome, crm):
        nome, crm = (nome or "").strip(), (crm or "").strip()
        if not nome or not crm:
            raise ErroServico("Nome e registro profissional são obrigatórios")
        m = Medico(self._prox_mid, nome, crm)
        self._prox_mid += 1
        self.medicos.put(m.id, m)
        self.livres.inserir(m)
        self._log("medico_cadastrado", medico=m, detalhe=crm)
        return m

    def definir_disponibilidade(self, mid, disponivel):
        m = self._medico(mid)
        if m.situacao == OCUPADO:
            raise ErroServico("Médico ocupado: conclua ou cancele a consulta antes", 409)
        if disponivel and m.situacao == INDISPONIVEL:
            m.situacao = DISPONIVEL
            self.livres.inserir(m)
        elif not disponivel and m.situacao == DISPONIVEL:
            self.livres.remover(m.id)
            m.situacao = INDISPONIVEL
        self._log("disponibilidade", medico=m, detalhe=m.situacao)
        return m

    def _liberar(self, m):
        m.situacao, m.paciente_id = DISPONIVEL, None
        self.livres.inserir(m)

    # ----------atendimento----------------
    def chamar_proximo(self):
        p = self.fila.topo()
        if p is None:
            raise ErroServico("Não há pacientes aguardando", 409)
        m = self.livres.topo()
        if m is None:   # nada foi removido da fila
            raise ErroServico("Não há médico disponível; paciente permanece na fila", 409)
        self.fila.extrair()
        self.chegadas.remover(p.chave_chegada())
        self.livres.extrair()
        anterior = (m.ultima_atribuicao, m.ultima_atribuicao_hora)
        self._tick += 1
        m.ultima_atribuicao, m.ultima_atribuicao_hora = self._tick, self._relogio()
        m.situacao, m.paciente_id = OCUPADO, p.id
        p.situacao, p.medico_id = EM_ATENDIMENTO, m.id
        self.desfazer.empilhar((p.id, m.id, anterior))
        self._log("chamada", p, m, f"risco {p.risco}")
        return p, m

    def concluir(self, pid):
        p = self._paciente(pid)
        if p.situacao != EM_ATENDIMENTO:
            raise ErroServico("Paciente não está em atendimento", 409)
        m = self._medico(p.medico_id)
        m.concluidas += 1               # só aqui o contador sobe
        p.situacao = CONCLUIDO
        self._liberar(m)
        self._log("conclusao", p, m)
        return p, m

    def desfazer_chamada(self):
        """Desfaz a chamada mais recente ainda em andamento (não conta como atendimento)."""
        while True:
            reg = self.desfazer.desempilhar()
            if reg is None:
                raise ErroServico("Nada a desfazer", 409)
            pid, mid, anterior = reg
            p, m = self._paciente(pid), self._medico(mid)
            if p.situacao == EM_ATENDIMENTO and p.medico_id == mid:
                break                   # registros obsoletos (já concluídos/cancelados) são descartados
        m.ultima_atribuicao, m.ultima_atribuicao_hora = anterior
        self._liberar(m)
        p.situacao, p.medico_id = AGUARDANDO, None
        self.chegadas.inserir(p.chave_chegada(), p)
        self.fila.inserir(p)
        self._log("chamada_desfeita", p, m)
        return p, m

    # ---------- consultas--------------
    def buscar_paciente(self, pid):
        return self._paciente(pid)

    def listar_pacientes(self):
        return sorted(self.pacientes.valores(), key=lambda p: p.id)

    def listar_medicos(self):
        return sorted(self.medicos.valores(), key=lambda m: m.id)

    def fila_ordem_chamada(self):
        return self.fila.em_ordem()

    def fila_ordem_chegada(self):
        return self.chegadas.em_ordem()

    def painel(self):
        c = {AGUARDANDO: 0, EM_ATENDIMENTO: 0, CONCLUIDO: 0, CANCELADO: 0}
        for p in self.pacientes.valores():
            c[p.situacao] += 1
        d = {DISPONIVEL: 0, OCUPADO: 0, INDISPONIVEL: 0}
        for m in self.medicos.valores():
            d[m.situacao] += 1
        return {"pacientes": c, "medicos": d}

    def historico_lista(self, paciente_id=None):
        return [e for e in self.historico if paciente_id is None or e["paciente_id"] == paciente_id]

    # ------------serialização-------------
    @staticmethod
    def _fmt(ts):
        return None if ts is None else datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")

    def paciente_dict(self, p):
        return {"id": p.id, "nome": p.nome, "chegada": self._fmt(p.chegada), "risco": p.risco,
                "risco_nome": RISCOS[p.risco], "situacao": p.situacao, "medico_id": p.medico_id}

    def medico_dict(self, m):
        return {"id": m.id, "nome": m.nome, "crm": m.crm, "situacao": m.situacao,
                "concluidas": m.concluidas, "ultima_atribuicao": m.ultima_atribuicao_hora and self._fmt(m.ultima_atribuicao_hora),
                "paciente_id": m.paciente_id}

    def historico_dict(self, e):
        return dict(e, hora=self._fmt(e["hora"]))
