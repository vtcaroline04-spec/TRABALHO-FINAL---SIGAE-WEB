"""Servidor HTTP (biblioteca padrão) + API JSON do HVC.  Uso: python3 servidor.py [porta]"""
import json
import os
import sys
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from servico import Servico, ErroServico

SVC = Servico()
TRAVA = threading.Lock()
RAIZ = os.path.dirname(os.path.abspath(__file__))
CRITICAS = ("cancel", "complete", "call-next", "undo", "reset")


def tempo(txt):
    if txt in (None, ""):
        return None
    try:
        return int(datetime.fromisoformat(txt).timestamp())
    except (ValueError, TypeError):
        raise ErroServico("Horário de chegada inválido")


def inteiro(v, nome="valor"):
    try:
        return int(v)
    except (ValueError, TypeError):
        raise ErroServico(f"{nome} inválido")


def semear():
    """Dados de demonstração: 3 médicos e pacientes fora de ordem cronológica."""
    SVC.reiniciar()
    for n, c in (("Dra. Ana Souza", "CRM-0001"), ("Dr. Bruno Lima", "CRM-0002"), ("Dra. Carla Dias", "CRM-0003")):
        SVC.cadastrar_medico(n, c)
    base = int(datetime.now().replace(second=0, microsecond=0).timestamp())
    for nome, risco, delta in (("Paciente Tarde", 3, -10), ("Paciente Cedo", 3, -60), ("Paciente Grave", 1, -5),
                               ("Paciente Leve", 5, -90), ("Paciente Meio", 3, -30), ("Paciente Urgente", 2, -20)):
        SVC.cadastrar_paciente(nome, risco, base + delta * 60)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _enviar(self, codigo, corpo, tipo="application/json; charset=utf-8"):
        dados = corpo if isinstance(corpo, bytes) else json.dumps(corpo, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def _tratar(self, metodo):
        url, _, qs = self.path.partition("?")
        if metodo == "GET" and not url.startswith("/api/"):
            with open(os.path.join(RAIZ, "static", "index.html"), "rb") as f:
                return self._enviar(200, f.read(), "text/html; charset=utf-8")
        corpo = {}
        if metodo == "POST":
            n = int(self.headers.get("Content-Length") or 0)
            try:
                corpo = json.loads(self.rfile.read(n) or b"{}")
                if not isinstance(corpo, dict):
                    raise ValueError
            except ValueError:
                return self._enviar(400, {"erro": "JSON inválido"})
        partes = [x for x in url.split("/") if x][1:]   # remove "api"
        try:
            with TRAVA:
                if metodo == "POST" and partes and (partes[-1] in CRITICAS) and corpo.get("confirmar") is not True:
                    raise ErroServico("Operação crítica exige confirmação (confirmar: true)")
                res = self._rotear(metodo, partes, corpo, qs)
            self._enviar(200, res)
        except ErroServico as e:
            self._enviar(e.codigo, {"erro": str(e)})
        except Exception as e:  # nunca derrubar o servidor
            self._enviar(500, {"erro": f"Erro interno: {e}"})

    def _rotear(self, metodo, p, c, qs):
        s = SVC
        if metodo == "GET":
            if p == ["painel"]:
                return s.painel()
            if p == ["pacientes"]:
                return [s.paciente_dict(x) for x in s.listar_pacientes()]
            if len(p) == 2 and p[0] == "pacientes":
                return s.paciente_dict(s.buscar_paciente(inteiro(p[1], "ID")))
            if p == ["proximo"]:    # só espia o topo dos dois heaps, sem remover nada
                pac, med = s.fila.topo(), s.livres.topo()
                return {"paciente": pac and s.paciente_dict(pac), "medico": med and s.medico_dict(med)}
            if p == ["fila"]:
                return {"chamada": [s.paciente_dict(x) for x in s.fila_ordem_chamada()],
                        "chegada": [s.paciente_dict(x) for x in s.fila_ordem_chegada()]}
            if p == ["medicos"]:
                return [s.medico_dict(x) for x in s.listar_medicos()]
            if len(p) == 2 and p[0] == "medicos":
                return s.medico_dict(s._medico(inteiro(p[1], "ID")))
            if p == ["historico"]:
                pid = None
                if qs.startswith("paciente_id="):
                    pid = inteiro(qs.split("=", 1)[1], "ID")
                return [s.historico_dict(e) for e in s.historico_lista(pid)]
        else:
            if p == ["pacientes"]:
                return s.paciente_dict(s.cadastrar_paciente(c.get("nome"), c.get("risco"), tempo(c.get("chegada"))))
            if len(p) == 3 and p[0] == "pacientes":
                pid = inteiro(p[1], "ID")
                if p[2] == "reclassify":
                    return s.paciente_dict(s.reclassificar(pid, c.get("risco")))
                if p[2] == "cancel":
                    return s.paciente_dict(s.cancelar_paciente(pid))
                if p[2] == "complete":
                    return s.paciente_dict(s.concluir(pid)[0])
            if p == ["call-next"]:
                pac, med = s.chamar_proximo()
                return {"paciente": s.paciente_dict(pac), "medico": s.medico_dict(med)}
            if p == ["undo"]:
                pac, med = s.desfazer_chamada()
                return {"paciente": s.paciente_dict(pac), "medico": s.medico_dict(med)}
            if p == ["medicos"]:
                return s.medico_dict(s.cadastrar_medico(c.get("nome"), c.get("crm")))
            if len(p) == 3 and p[0] == "medicos" and p[2] == "availability":
                return s.medico_dict(s.definir_disponibilidade(inteiro(p[1], "ID"), bool(c.get("disponivel"))))
            if p == ["reset"]:
                s.reiniciar()
                return {"ok": True}
            if p == ["seed"]:
                semear()
                return {"ok": True}
        raise ErroServico("Rota não encontrada", 404)

    def do_GET(self):
        self._tratar("GET")

    def do_POST(self):
        self._tratar("POST")


if __name__ == "__main__":
    porta = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get("PORT", 8000))
    print(f"HVC rodando em http://localhost:{porta}")
    ThreadingHTTPServer(("0.0.0.0", porta), Handler).serve_forever()
