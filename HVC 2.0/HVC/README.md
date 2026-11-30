# HVC · Sistema de Atendimento da UPA

Aplicação web (front-end + API + lógica) para recepção, triagem, fila de prioridade e distribuição de consultas entre médicos.
Só usa a **biblioteca padrão do Python 3**, nenhuma instalação é necessária além do próprio Python.
Todas as estruturas de dados foram implementadas pela equipe (pasta `estruturas/`); não há `heapq`, `bisect`, `collections` nem biblioteca de árvore.

## Como executar (local)

O sistema tem duas partes: a tela (`static/index.html`) e o servidor (`servidor.py`), que responde à API.
**É preciso rodar o servidor.** Abrir só o `index.html` com o Live Server ou com o navegador integrado do VS Code mostra a tela, mas os dados não carregam, porque esses recursos não executam Python.

```bash
python servidor.py          # (ou python3 / py)  abre em http://localhost:8000
python servidor.py 9000     # outra porta (ou variável PORT)
```

Depois abra **http://localhost:8000** no navegador. Execute o comando dentro da pasta que contém o `servidor.py` e deixe o terminal aberto.
Na tela, use **"Dados de exemplo"** (canto superior direito) para carregar 3 médicos e 6 pacientes fora de ordem cronológica.

## Como executar os testes

```bash
python -m unittest discover -v      # 27 testes; saída salva em evidencia_testes.txt
```

## Publicar online (Render)

Novo *Web Service* apontando para o repositório. Build command: *(vazio)*. Start command: `python3 servidor.py` (o servidor lê a variável `PORT` sozinho).

## Estrutura

| Arquivo | Conteúdo |
|---|---|
| `estruturas/tabela_hash.py` | Tabela hash com encadeamento separado e redimensionamento |
| `estruturas/heap.py` | Heap binário mínimo **indexado** (remoção/atualização por ID) |
| `estruturas/avl.py` | Árvore AVL |
| `estruturas/listas.py` | Lista encadeada e pilha |
| `servico.py` | Regras de negócio (pacientes, médicos, chamada, desfazer, histórico) |
| `servidor.py` | Servidor HTTP e API JSON |
| `static/index.html` | Interface web |
| `tests/` | Testes automatizados |
| `RELATORIO.md` | Decisões arquiteturais e análise de complexidade |
| `evidencia_testes.txt` | Saída dos testes executados |

## Telas

Início (painel, fila e próximo atendimento) · Chegada (novo cadastro) · Triagem (reclassificação) · Equipe médica · Consultas (atendimentos simultâneos) · Diário (histórico).
Operações críticas (chamar, concluir, cancelar, desfazer, reclassificar, limpar) pedem confirmação, e a API as recusa sem `"confirmar": true`.

## Roteiro sugerido para a defesa

1. *Dados de exemplo*: mostrar na fila que a ordem de **chamada** (risco, chegada, ID) difere da ordem **cronológica** (AVL).
2. Cadastrar paciente com horário anterior aos existentes (fora de ordem) e com risco repetido, e ver o desempate.
3. Chamar 3 pacientes: médicos 1, 2, 3 (todos com 0, desempate por ID). Concluir em ordem diferente e chamar de novo: o médico há mais tempo sem paciente vem primeiro.
4. Caso adverso: marcar todos os médicos como indisponíveis e chamar. Dá erro e o paciente **permanece** na fila.
5. Reclassificar um paciente "Não urgente" para "Emergência": vai ao topo, sem duplicar.
6. Cancelar uma consulta em andamento: o contador do médico não sobe. Desfazer a última chamada.
7. Buscar por ID (campo de busca do painel com um número): consulta na tabela hash.
