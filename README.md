# Mentalista

Skills da Zoppy para analisar a aquisição paga, diagnosticar funis e gerenciar campanhas no Meta Ads. O ciclo segue MASP/PDCA e cruza os dados de mídia com os resultados comerciais do HubSpot.

## Skills

| Análise | Gestão |
| --- | --- |
| [`mentalista`](skills/mentalista/SKILL.md) · conduz o ciclo | [`gestor-trafego`](skills/gestor-trafego/SKILL.md) · encaminha pedidos de execução |
| [`analise-diaria`](skills/analise-diaria/SKILL.md) · compara realizado e previsão | [`meta-ads-campanha-nova`](skills/meta-ads-campanha-nova/SKILL.md) · cria campanhas |
| [`diagnostico-funil`](skills/diagnostico-funil/SKILL.md) · investiga os desvios e acertos | [`meta-ads-adicionar`](skills/meta-ads-adicionar/SKILL.md) · adiciona conjuntos e anúncios |
| [`analise-criativa`](skills/analise-criativa/SKILL.md) · avalia criativo, roteiro, copy e página | [`meta-ads-editar`](skills/meta-ads-editar/SKILL.md) · edita e pausa itens existentes |
| [`plano-de-acao`](skills/plano-de-acao/SKILL.md) · simula melhorias e registra ações escolhidas | |
| [`verificacao-acoes`](skills/verificacao-acoes/SKILL.md) · compara o antes e o depois | |

O ciclo ainda está em teste e termina na avaliação do plano. Pedidos diretos de alteração no Meta passam pela confirmação do usuário. Novos itens são criados pausados.

## Instalação e configuração

1. Clone o repositório e disponibilize as dez pastas de `skills/` juntas no diretório de skills do seu agente. No Codex, use `~/.codex/skills/` para instalar no perfil ou `.agents/skills/` para o projeto. No Claude Code, use `~/.claude/skills/` ou `.claude/skills/`. Mantenha as pastas como irmãs para preservar a importação entre scripts.
2. Use Python 3.10 ou mais recente. Para consultar planilhas, páginas e roteiros, instale `python -m pip install -r requirements.txt`. Para preparar trechos de vídeo, disponibilize `ffmpeg` e `ffprobe` no `PATH`.
3. Para a análise diária e a verificação, conecte o PostgreSQL de métricas (`zoppy_postgres`, banco `mkt_metrics`) e o HubSpot à sessão do agente. As skills contêm as consultas e os formatos esperados.
4. Para usar a Marketing API, defina `META_AD_ACCOUNT_ID` e `META_ACCESS_TOKEN` (ou `META_ADS_ACCESS`). Para gestão de campanhas, confirme os IDs da Página, Instagram, beneficiário, pagador e pixel. Veja o [guia da Marketing API](skills/gestor-trafego/references/instalar-skills-trafego.md).
5. Configure os arquivos locais conforme a tabela. Em cada pasta de skill, `config.local.json` substitui apenas as chaves informadas do `config.json`. Esses arquivos ficam fora do Git. Mantenha a chave da conta de serviço Google fora do repositório.

| Skill | Chaves locais e variáveis de ambiente |
| --- | --- |
| `analise-diaria` | `planilha_key` ou `PLANILHA_TP_KEY` para a previsão. `conta_servico` ou `GOOGLE_SA_JSON` para o caminho da chave Google. Ajuste `aba` e `bloco` se a estrutura da planilha mudar. |
| `analise-criativa` | `painel_anuncios_key` para a planilha de anúncios e `pasta_copy_drive` para a pasta de roteiros. Use `conta_servico` ou `GOOGLE_SA_JSON` para a chave Google e `biblioteca_dir` ou `MENTALISTA_BIBLIOTECA` para a biblioteca local. |
| `plano-de-acao` | `registro_dir` ou `MENTALISTA_REGISTRO` para guardar `acoes.csv` e `aprendizados.md`. A verificação usa o mesmo registro. |

As variáveis de ambiente têm prioridade. Ao rodar do clone, `biblioteca/` e `registro/` são criadas na raiz quando usadas. Ao instalar as skills em outro diretório, configure caminhos absolutos locais para compartilhar o registro e a biblioteca entre sessões.

Para começar, peça “roda a análise diária dos funis” ou “mostra como está montado o anúncio [código]”. Consulte a [arquitetura](ARQUITETURA-SKILLS.md) para ver como as etapas se ligam.
