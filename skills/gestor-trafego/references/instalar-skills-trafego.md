# Configurar a Marketing API do Meta

Siga a [instalação do Mentalista](../../../README.md) para manter `gestor-trafego` e as skills de Meta Ads no mesmo diretório de skills.

1. Defina `META_AD_ACCOUNT_ID` com o ID numérico da conta de anúncios autorizada. O script também aceita o prefixo `act_`.
2. Disponibilize o token da conta para a sessão do agente em `META_ACCESS_TOKEN` ou `META_ADS_ACCESS`. No Windows, o script também lê essas variáveis quando configuradas no ambiente do usuário. Guarde o token em uma variável ou no gerenciador de segredos da sessão.
3. Rode `check` para conferir o acesso e o nome da conta. Esse comando consulta a API em modo de leitura.

No Windows, a partir da raiz do clone:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File ./skills/gestor-trafego/scripts/meta.ps1 check
```

Se o lançador encontrar apenas o atalho da Microsoft Store, configure `META_API_PYTHON` com o caminho absoluto do `python.exe` instalado.

No macOS e no Linux, a partir da raiz do clone:

```bash
python3 -X utf8 skills/gestor-trafego/scripts/meta_api.py check
```

Para montar um anúncio, use os IDs da Página, Instagram, beneficiário, pagador e pixel da conta escolhida nos campos indicados pela skill. O script mostra o payload antes do envio. Use `--confirm` depois da aprovação da alteração.
