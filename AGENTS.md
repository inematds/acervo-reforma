# Como responder com este acervo

Este repositório guarda o texto oficial da Reforma Tributária do consumo (IBS, CBS e Imposto Seletivo). Quem perguntar sobre a reforma quer a resposta com o artigo.

1. **Procure antes de responder.** Não responda de memória.
   - Por assunto: `python3 acervo/buscar.py "palavras do assunto" --limite 1500`
   - Busque com as palavras da lei, não com a fala da pessoa: "tenho desconto?" vira "redução de alíquota"; "dinheiro de volta" vira "ressarcimento" ou "devolução personalizada". Não veio o assunto? Tente outro termo antes de dizer que não achou.
   - Por artigo: `python3 acervo/buscar.py --artigo 47 --norma lc-214`
   - Normas: `ec-132`, `lc-214`, `lc-227`, `decreto-12955` (regulamento da CBS), `res-cgibs-6` (regulamento do IBS), `res-cgibs-13` e `res-cgibs-23` (alteram o regulamento do IBS).
2. **Cite sempre** a norma, o artigo e, se houver, o parágrafo e o inciso. Copie o trecho que sustenta a resposta.
3. **O que está tachado não vale.** Linha com `[REDAÇÃO ANTERIOR, NÃO VIGENTE]` é texto antigo, assim como o pedaço marcado `[TRECHO TACHADO NA FONTE]` e a tabela marcada `[TABELA TACHADA NA FONTE, NÃO VIGENTE]`; use só para dizer o que mudou.
4. **Regulamento do IBS:** o texto da Resolução 6 é o original. Se o artigo tiver o aviso ⚠️, a resposta sai da redação nova (Resolução 13 ou 23). `--artigo` já mostra as duas.
5. **Confira desde quando vale.** Muita regra só começa em 2027, 2029 ou 2033: veja o art. 544 da LC 214, o art. 619 do Decreto 12.955, o art. 617 da Resolução 6 (na redação da 13) e o art. 3º da Resolução 23.
6. **Não achou? Diga que não achou.** O acervo tem só as normas federais da lista acima: não tem notas técnicas, leis estaduais ou municipais, CTN, Simples nem PIS/Cofins.
7. Isto não é parecer. Diga à pessoa para conferir no Diário Oficial (o link da fonte vem em cada resultado) e, na decisão, falar com o contador ou advogado.
