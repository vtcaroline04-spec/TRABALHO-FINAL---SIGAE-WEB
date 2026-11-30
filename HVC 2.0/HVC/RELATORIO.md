# Relatório de decisões arquiteturais — HVC

Notação: *n* = pacientes ativos, *m* = médicos, *k* = tamanho da tabela hash.

## 1. Visão geral: qual estrutura resolve qual necessidade

| Necessidade | Estrutura escolhida | Onde |
|---|---|---|
| Buscar por identificador | **Tabela hash** (ID → paciente / médico) | `Servico.pacientes`, `Servico.medicos` |
| Organização por chegada | **Árvore AVL** (chave = chegada, ID) | `Servico.chegadas` |
| Prioridade dos pacientes | **Heap binário mínimo indexado** (chave = risco, chegada, ID) | `Servico.fila` |
| Distribuição dos médicos | **Heap binário mínimo indexado** (chave = concluídas, última atribuição, ID) | `Servico.livres` |
| Histórico de consultas | **Lista encadeada** (inserção no início) | `Servico.historico` |
| Desfazer chamada | **Pilha** | `Servico.desfazer` |

Todas usadas de fato pelo sistema (ver `servico.py`). O heap é *indexado*: uma tabela hash interna guarda ID → posição, o que permite remover ou reposicionar um item qualquer em O(log n) — necessário para cancelamento, reclassificação e para tirar um médico de escala.

## 2. Justificativas por necessidade

### 2.1 Busca por ID — tabela hash
- **Operações predominantes:** inserir cadastro, consultar por ID (muito frequente: toda ação da interface começa por um ID).
- **Custo:** inserção, busca, remoção e atualização **O(1) esperado**; redimensionamento dobra a capacidade quando a carga passa de 0,75 (custo amortizado O(1)).
- **Pior caso:** O(n) se todas as chaves colidirem. Mitigado pelo hash multiplicativo de Knuth para inteiros e pela baixa carga.
- **Manutenção:** simples; só o redimensionamento exige cuidado.
- **Empate/colisão:** encadeamento separado; chaves iguais atualizam o valor, não duplicam. (Colisão de hash ≠ critério de desempate da fila, que é tratado na seção 2.3.)
- **Descartadas:** *lista encadeada* — busca O(n); *AVL por ID* — O(log n) garantido, mas sem necessidade de ordenação por ID e com constante maior; a tabela hash é mais simples e rápida no caso esperado.

### 2.2 Organização por chegada — árvore AVL
- **Operações predominantes:** inserir (inclusive **fora de ordem cronológica**), remover (chamada/cancelamento) e percorrer em ordem cronológica.
- **Custo:** inserção, busca, remoção **O(log n)**; percurso em-ordem O(n). Atualização de chegada = remover + inserir, O(log n).
- **Pior caso:** O(log n) **garantido** (altura ≤ 1,44·log₂ n); testado inserindo 1024 chaves já ordenadas.
- **Manutenção:** rotações aumentam a complexidade do código, mas isolada na classe.
- **Empate:** chave composta (chegada, ID) → nunca há duas chaves iguais.
- **Descartadas:** *lista encadeada* — inserir fora de ordem exige varrer, O(n); *fila simples* — não aceita inserção fora de ordem nem remoção do meio; *BST sem balanceamento* — degenera para O(n) com chegadas quase ordenadas (o caso mais comum); *heap* — não percorre em ordem sem destruir a estrutura.

### 2.3 Prioridade dos pacientes — heap binário indexado
- **Operações predominantes:** inserir, consultar o próximo (topo), extrair, reclassificar e cancelar.
- **Custo:** inserir, extrair, remover por ID e atualizar chave **O(log n)**; topo **O(1)**; listar em ordem de chamada O(n log n) (só para exibição).
- **Pior caso:** O(log n) em todas as operações (árvore completa, altura ⌊log₂ n⌋).
- **Manutenção:** o índice ID → posição deve ser atualizado a cada troca (centralizado em `_trocar`).
- **Empate:** chave `(risco, chegada, ID)`: risco prevalece; depois menor horário de chegada; depois menor ID. IDs são únicos, logo a ordem é total e determinística.
- **Descartadas:** *AVL ordenada por prioridade* — também O(log n), mas o mínimo custa O(log n) e há mais rotações; *lista ordenada* — inserir O(n); *5 filas FIFO (uma por risco)* — funcionaria para chamar, mas não suporta chegadas fora de ordem nem reclassificação sem varrer a fila (O(n)); *pilha* — LIFO viola a prioridade.

### 2.4 Distribuição dos médicos — heap binário indexado
- **Operações predominantes:** escolher o médico disponível de menor carga, retirá-lo ao chamar, devolvê-lo ao concluir/cancelar, tirá-lo/colocá-lo de escala.
- **Custo:** escolher O(1); retirar, devolver, remover por ID **O(log m)**.
- **Pior caso:** O(log m).
- **Empate:** chave `(consultas concluídas, última atribuição, ID)`: menos consultas → há mais tempo sem receber paciente (tick lógico menor; 0 = nunca) → menor ID.
- **Detalhe de projeto:** só médicos **disponíveis** ficam no heap. Médico ocupado ou indisponível sai do heap, então **não pode ser escalado simultaneamente**, e a chave só muda enquanto o médico está fora do heap (não é preciso reordenar no lugar).
- **Descartadas:** *varredura linear* — O(m) por chamada (aceitável com 3 médicos, mas não escala e não demonstra estrutura); *fila circular (round-robin)* — ignora o número de consultas concluídas, violando a regra; *AVL* — equivalente em custo, mais código para obter apenas o mínimo.

### 2.5 Histórico e desfazer — lista encadeada e pilha
- **Histórico:** só inserções e leitura do mais recente para o mais antigo → lista com inserção no início O(1); percurso O(n). Descartado: vetor com `insert(0)` (O(n)).
- **Desfazer:** a última chamada é a primeira a ser desfeita → pilha LIFO, O(1). Registros de chamadas já concluídas/canceladas são descartados ao desfazer.

## 3. Regras de negócio garantidas
- **ID único automático** (contadores) para pacientes e médicos.
- **Chamada atômica:** só remove o paciente da fila depois de confirmar que há médico disponível; sem médico, nada é alterado.
- **Contador de consultas** do médico só aumenta em `concluir`; cancelamento e desfazer não contam.
- **Sem duplicatas/órfãos:** o mesmo objeto `Paciente` é referenciado pela tabela hash, pela AVL e pelo heap; reclassificar altera o objeto e reposiciona no heap, cancelar/chamar remove das duas estruturas de espera, desfazer reinsere nas duas.
- **Situações:** aguardando → em atendimento → concluído; aguardando/em atendimento → cancelado.
- **Médico ocupado** não pode mudar disponibilidade.

## 4. Tabela-resumo de complexidade

| Operação | Estrutura | Média | Pior caso |
|---|---|---|---|
| Cadastrar paciente | hash + AVL + heap | O(log n) | O(log n)* |
| Buscar paciente por ID | hash | O(1) | O(n)* |
| Chamar próximo | heap pacientes + heap médicos + AVL | O(log n + log m) | O(log n + log m) |
| Reclassificar | heap (atualizar) | O(log n) | O(log n) |
| Cancelar | heap/AVL (remover) | O(log n) | O(log n) |
| Concluir | heap médicos | O(log m) | O(log m) |
| Alterar disponibilidade | heap médicos | O(log m) | O(log m) |
| Listar ordem de chamada | heap (cópia + extrações) | O(n log n) | O(n log n) |
| Listar ordem cronológica | AVL em-ordem | O(n) | O(n) |
| Registrar histórico / empilhar | lista / pilha | O(1) | O(1) |

\* o pior caso da tabela hash (O(n)) exigiria colisão total; com o redimensionamento amortizado, as operações de hash são O(1) esperado.

## 5. Evidência de testes
27 testes automatizados (`tests/`), saída completa em `evidencia_testes.txt`.
- **Estruturas:** hash (colisões, redimensionamento, remoção), heap (ordem, remoção arbitrária, atualização), AVL (balanceamento com entrada ordenada, remoção), pilha e lista.
- **Regras:** risco sobre chegada; desempate por chegada e depois ID; inserção fora de ordem cronológica; risco repetido; reclassificação sem duplicar; ≥ 3 médicos com desempate por carga, tempo e ID; médico ocupado não recebe outro; sem médico disponível o paciente permanece na fila; cancelamento não conta; atendimentos simultâneos; desfazer; histórico.
