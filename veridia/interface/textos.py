"""Narrativa, instruções e mensagens (o único lugar com texto do jogo).

Princípio: o enunciado fixa o cenário (Verídia, a CIV, o Analista, os cinco selos,
o Cofre de Verificação, o nome e a mensagem de abertura de cada fase). Este módulo
mantém esses textos e dá a cada elemento um significado concreto de auditoria,
para que a história ajude a entender as regras (enunciado §13, Etapa 10).

Tradução usada em todo o jogo:
    registro      → uma linha do resultado de uma seção, como chegou à central de apuração
    evidência     → documento físico de uma seção (boletim, lacre, termo...)
    custódia      → o livro de custódia: a lista, em ordem, dos documentos aceitos
    pista         → documento ou código que a equipe recebe num local e que libera passagens
    porta         → acesso trancado, liberado num terminal
    energia       → horas que ainda restam no plantão da equipe
    estado        → a situação completa da equipe: local, pistas, portas e energia
    solver        → o verificador automático da CIV (BFS/DFS)
    selo          → a assinatura da CIV em cada etapa comprovada
    Cofre de Verificação → onde ficam as mídias originais das urnas; só abre com os cinco selos
"""

TITULO = "URNA LÓGICA · O Enigma de Verídia"

INTRO = (
    "Verídia, 2042. Fim do dia da eleição municipal.\n"
    "As seções eleitorais já enviaram seus resultados para a central de apuração da cidade.\n"
    "Às 19h12, durante a cópia de segurança, o sistema de auditoria travou. Nenhum dado foi\n"
    "alterado, mas os registros ficaram fora de ordem e o histórico que mostrava por onde\n"
    "cada documento passou se perdeu.\n"
    "\n"
    "Você é Analista de Integridade de Dados da Comissão Independente de Verificação (CIV),\n"
    "um grupo apartidário. Até amanhã de manhã, a CIV precisa responder: dá para refazer,\n"
    "passo a passo, o caminho entre os registros, os locais de votação e o relatório final?\n"
    "\n"
    "O trabalho tem cinco etapas. Cada etapa comprovada recebe um selo de auditoria.\n"
    "Com os cinco selos, o Cofre de Verificação, onde estão as mídias originais das urnas,\n"
    "é aberto para a conferência final.\n"
    "Tudo aqui é fictício: o objetivo não é favorecer ninguém, é verificar se a apuração\n"
    "pode ser reconstruída."
)

# Mensagens de abertura: texto do enunciado (§5 a §9), sem alteração.
ABERTURAS = {
    1: "Alerta: o arquivo de registros chegou fora de ordem.\n"
       "A sequência original foi perdida.\n"
       "Antes de investigar, precisamos organizar os dados sem perder nenhum registro.",
    2: "Os registros foram organizados.\n"
       "Agora precisamos movimentar as evidências sem quebrar a sequência de processamento.\n"
       "Atenção: algumas ações podem ser desfeitas; outras obedecem à ordem de chegada.",
    3: "As evidências estão organizadas, mas a trilha entre os locais foi fragmentada.\n"
       "Há caminhos alternativos, conexões interrompidas e passagens que dependem de pistas já coletadas.\n"
       "Reconstrua a rota sem se perder no mapa.",
    4: "O sistema está explorando caminhos repetidos.\n"
       "Para não investigar a mesma configuração indefinidamente, precisamos reconhecer estados já visitados.\n"
       "O cofre só abre quando a memória do sistema estiver organizada.",
    5: "Todos os selos foram recuperados.\n"
       "Agora é preciso reconstruir a trilha completa, conferir as evidências e demonstrar que o\n"
       "resultado do jogo decorre das regras e não de uma resposta pré-programada.",
}

# O que está acontecendo, em termos concretos (vem logo depois da abertura).
SITUACOES = {
    1: "Cada registro é uma linha do resultado de uma seção: zona, seção, a opção votada (um código\n"
       "fictício), o horário em que a central processou a linha e a situação da conferência.\n"
       "Com o travamento, os registros deste arquivo ficaram embaralhados.",
    2: "Na mesa de triagem chegam, um por vez, os documentos físicos de uma seção eleitoral.\n"
       "Eles precisam ser lançados no livro de custódia na ordem que o protocolo da CIV exige:\n"
       "primeiro o boletim de urna, depois o comprovante de transmissão, depois o lacre da urna\n"
       "e, por fim, o termo de encerramento. O que não faz parte dessa cadeia vai para o arquivo.",
    3: "Para provar por onde os documentos passaram, a equipe da CIV refaz o percurso em pessoa:\n"
       "sai da Central de Auditoria e precisa chegar ao Centro de Validação antes do fim do plantão.\n"
       "Alguns prédios só deixam entrar quem traz um documento recebido em outro lugar.",
    4: "O 'sistema' é o verificador automático da CIV. Ele testa as situações possíveis da equipe\n"
       "no mapa da Fase 3 para confirmar que existe uma rota válida. Sem memória, ele volta às\n"
       "mesmas situações milhares de vezes. A solução é um índice das situações já conferidas,\n"
       "organizado como árvore AVL: o cofre dos estados.",
    5: "Agora a CIV audita o lote de uma zona de ponta a ponta: ordenar os registros, lançar no livro\n"
       "de custódia os que já foram conferidos, refazer o percurso até o Centro de Validação e emitir\n"
       "o parecer. O parecer (relatório de encerramento) refaz todas as conferências pelas regras.",
}

# Uma linha por fase, para menus e cartões.
RESUMOS = {
    1: "Ordene os registros embaralhados na ordem que a auditoria exige.",
    2: "Lance os documentos no livro de custódia na ordem do protocolo.",
    3: "Leve a equipe até o Centro de Validação antes do fim do plantão.",
    4: "Monte o índice que impede o verificador de repetir trabalho.",
    5: "Audite um lote inteiro e emita o parecer da CIV.",
}

GLOSSARIO = [
    ("registro", "uma linha do resultado de uma seção (zona, seção, opção, horário, situação)"),
    ("evidência", "documento físico de uma seção: boletim, comprovante, lacre, termo..."),
    ("custódia", "o livro de custódia: a lista, em ordem, dos documentos aceitos"),
    ("pista", "documento ou código que a equipe recebe num local e que libera passagens"),
    ("porta", "acesso trancado; é liberado num terminal"),
    ("energia", "horas que ainda restam no plantão da equipe"),
    ("estado", "a situação completa da equipe: local, pistas, portas e energia"),
    ("solver", "o verificador automático da CIV, que procura a solução sozinho (BFS/DFS)"),
    ("selo", "a assinatura da CIV em cada etapa comprovada"),
]

INSTRUCOES = (
    "Menu principal: digite o número da opção.\n"
    "Dentro de uma fase: 'ajuda' lista os comandos, 'estado' mostra as estruturas,\n"
    "'desfazer' desfaz a última ação, 'reiniciar' recomeça só a fase, 'voltar' retorna ao menu.\n"
    "Cada fase concluída concede um selo. Com os cinco selos, o Cofre de Verificação abre.\n"
    "\n"
    "Glossário:\n"
    + "\n".join(f"  {termo:<10} {sentido}" for termo, sentido in GLOSSARIO)
)

EM_CONSTRUCAO = "Esta parte ainda está em construção."


def _caixa(linhas: list[str]) -> str:
    largura = max(len(x) for x in linhas)
    return "\n".join(["╔" + "═" * (largura + 4) + "╗"]
                     + [f"║  {x:<{largura}}  ║" for x in linhas]
                     + ["╚" + "═" * (largura + 4) + "╝"])


FINAL_LINHAS = [
    "O COFRE DE VERIFICAÇÃO SE ABRE",
    "",
    "Os cinco selos estão reunidos: registros ordenados, custódia completa,",
    "percurso validado, índice de estados organizado e parecer revalidado.",
    "A trilha entre registros, locais de votação e relatório foi reconstruída",
    "pelas regras, sem favorecer ninguém.",
    "",
    "Parecer da CIV: a apuração simulada de Verídia pode ser reconstruída.",
    "Missão cumprida, Analista de Integridade de Dados.",
]

FINAL = _caixa(FINAL_LINHAS)
