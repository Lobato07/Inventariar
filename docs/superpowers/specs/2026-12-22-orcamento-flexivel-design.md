# Versão 1.2.0: orçamento mais flexível

**Situação:** aprovado e implementado em 22/12/2026.

**Objetivo:** montar o orçamento do jeito que foi combinado com o cliente, sem mexer no cadastro de itens.

**Fora do escopo:** clientes salvos, WhatsApp, situação do orçamento (aprovado/recusado), cópia de segurança, logo/CNPJ/validade/observações no PDF.

**Não pode acontecer:** orçamento salvo na 1.1.0 deixar de abrir ou mudar de valor; o cadastro mudar por causa de algo feito no orçamento.

## Tela do orçamento

```
 Buscar item (código ou nome)    | Item           Qtd   Preço unit.  Desc.  Subtotal
 [______________________]        | Parafuso 5mm    10      R$ 0,45     0%    R$ 4,50
 Parafuso 5mm        R$ 0,50     | Conserto portão  1    R$ 150,00     0%  R$ 150,00
 P001                            |
 [ Adicionar ao orçamento ]      | Parafuso 5mm
 [ Item avulso...         ]      |    Preço [0,45]  Qtd [10]  Desc. % [0]  [Remover]
```

O nome do item (ou a mensagem de erro) passa para uma linha própria, acima dos campos: com três campos, não cabe ao lado na largura mínima da janela.

### 1. Preço só deste orçamento

- Campo **Preço** junto de Qtd e Desc. %, valendo enquanto se digita, como os outros dois.
- Mesmas regras do cadastro: zero é aceito; vazio, negativo e `1.500` são recusados com explicação.
- Preço inválido bloqueia salvar e gerar PDF.
- O `itens.txt` não muda.

### 2. Item avulso

- **Item avulso...** abre uma janela com Nome e Preço, os dois obrigatórios.
- Ao confirmar, entra no orçamento com qtd 1 e o cursor em Qtd. Não vai para o `itens.txt`.
- No PDF, a coluna Código fica vazia nessa linha.
- Para corrigir o nome, remove-se a linha e adiciona-se de novo. O preço muda no campo Preço.

### 3. Item repetido

- Adicionar um item cujo código já está no orçamento não cria outra linha: seleciona a que existe, põe o cursor em Qtd e avisa "Este item já está no orçamento.".
- A quantidade não é somada sozinha.
- Itens avulsos não têm código e podem se repetir.
- Orçamentos salvos que já têm linhas repetidas continuam como estão.
- Consequência: não dá mais para ter o mesmo item em duas linhas com descontos diferentes. Quem precisar usa um item avulso.

## Orçamentos salvos

### 4. Preços ao duplicar

- Se algum item, pelo código, tiver no cadastro um preço diferente do orçamento original, o app mostra a lista e pergunta (Sim/Não):

```
O preço destes itens é diferente no cadastro:

Parafuso 5mm: R$ 0,45 → R$ 0,60

Usar os preços do cadastro na cópia?
```

- **Sim** troca o preço de todos os listados; **Não** mantém os do original. O nome não muda em nenhum caso.
- A lista também inclui preços alterados à mão no original, porque o app não guarda essa diferença. Por isso ela mostra os valores.
- Avulsos e itens que saíram do cadastro mantêm o preço, sem pergunta.
- **Abrir** nunca pergunta nem muda preços.

### 5. Abrir pasta dos PDFs

- Botão **Abrir pasta dos PDFs** na aba, sempre habilitado. Abre `orcamentos/` no Windows e cria a pasta se ela ainda não existir.

## PDF

### 6. Desconto só quando houver

- A coluna "Desc. %" só aparece se algum item tiver desconto.
- As linhas "Subtotal" e "Desconto geral" só aparecem se houver desconto geral. Sem ele, o rodapé tem só o Total.
- Os cálculos não mudam.

## Abordagens

Como guardar o preço alterado e o item avulso:

1. **Na própria linha do orçamento (escolhida).** A linha já guarda código, nome e preço; basta trocar o preço ou deixar o código vazio. O arquivo salvo não muda de formato, então os da 1.1.0 abrem na 1.2.0 e vice-versa. Em troca, o app não sabe se um preço foi alterado à mão.
2. **Guardar também o preço original e um tipo "avulso".** Permitiria marcar na tela o que foi alterado, mas exige um formato novo, que a 1.1.0 não abre.
3. **Gravar o avulso no cadastro, escondido.** Mistura itens de um cliente só no `itens.txt`, que o usuário edita à mão.

## Construção

- Sem dependência nova. A regra de preço sai da validação do cadastro para uma função usada pelos dois lugares; a janela de item do cadastro é reaproveitada para o avulso.
- Testes: regra de preço, avulso salvo e reaberto, item repetido, duplicar com Sim e com Não, PDF com e sem descontos.
- Aparência conferida abrindo o app na largura mínima.
- Junto: `versao.py` para 1.2.0, decisões no `CLAUDE.md` e a frase desatualizada do `COMO_LANCAR_ATUALIZACAO.txt` (desde a 1.1.0 o app pergunta se quer salvar antes de atualizar).
- Publicar a versão (tag e envio ao GitHub) só quando o usuário pedir.
