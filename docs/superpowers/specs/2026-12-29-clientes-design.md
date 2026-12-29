# Versão 1.4.0: clientes e subclientes

**Situação:** aprovado e implementado em 29/12/2026.

**Objetivo:** atender famílias que voltam várias vezes sem redigitar dados nem procurar orçamentos numa lista única. Sugestão de um usuário do app (decoração de festas): o orçamento é da Alice Prado, a decoração é para a Clara.

**Fora do escopo:** desconto de aniversário automático, data de nascimento do subcliente, CPF/RG/endereço no PDF, senha ou criptografia, WhatsApp.

**Não pode acontecer:** orçamento salvo em versão anterior deixar de abrir ou sumir da lista; excluir ou renomear cliente apagar ou esconder orçamentos.

## Aba Clientes

- Criar, editar, excluir e buscar (por nome, subcliente ou telefone).
- Campos: nome, telefone, nascimento, CPF, RG, CEP, endereço e subclientes. Só o nome é obrigatório.
- Subcliente é só um nome; vários são separados por vírgula na ficha do cliente.
- Nome de cliente não repete (sem diferenciar maiúsculas e acentos): é por ele que se escolhe no orçamento.
- CPF com 11 números e CEP com 8, formatados ao salvar. Nascimento `dd/mm/aaaa` ou só os números. Telefone e RG são livres.
- Excluir não apaga orçamentos.

## Orçamento

- **Cliente** e **Subcliente** são campos em que se escolhe da lista ou se digita. Nome sem cadastro continua valendo.
- Trocar de cliente limpa o subcliente que não for do novo cliente.
- No mês do aniversário do **cliente**, aparece "Alice faz aniversário este mês (dia 12)" abaixo do campo. O desconto é digitado por quem vende no "Desconto geral %".
- **Duplicar** deixa cliente e subcliente em branco.

## Orçamentos salvos

```
Cliente [Alice Prado ▾]   Subcliente [Todos ▾]
Alice Prado › Clara    12/12/2026   R$ 1.850,00
Alice Prado             03/10/2026   R$   420,00
```

- Escolher um cliente mostra só os dele; digitar parte do nome continua filtrando.
- Orçamentos antigos aparecem junto do cliente cadastrado com o mesmo nome.
- Renomear o cliente muda o nome nos orçamentos ligados a ele.

## PDF

- "Orçamento para: Alice Prado" e, se houver subcliente, "Referente a: Clara". Nenhum outro dado do cliente aparece.

## Abordagens

1. **Um JSON por cliente em `clientes/`, e o orçamento guarda o id do cliente (escolhida).** Igual aos orçamentos salvos: arquivo ilegível não afeta os outros. Os campos novos do orçamento são opcionais, então o formato continua 1 e versões diferentes abrem os arquivos umas das outras.
2. **Um `.txt` editável, como o `itens.txt`.** Com 8 campos por linha, fácil de errar à mão.
3. **Ligar só pelo nome.** Mais simples, mas corrigir o nome do cliente soltaria os orçamentos dele.

## Limites conhecidos

- CPF e RG ficam em arquivo sem senha no computador.
- Mudar o nome de um subcliente não muda os orçamentos já salvos; o nome antigo continua no filtro.
