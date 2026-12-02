# Cards do perfil

Cada card do README é um SVG animado independente, gerado por [`render.py`](./render.py).
As animações usam CSS keyframes, SMIL e fontes embutidas como WOFF em data URI, então
funcionam dentro do sandbox de `<img>` do GitHub.

```bash
pip install fonttools pillow
GITHUB_TOKEN=$(gh auth token) python profile/render.py          # com animação
STATIC=1 GITHUB_TOKEN=$(gh auth token) python profile/render.py # quadro final
```

Os cards usam dados reais da API GraphQL do GitHub (avatar, contribuições do último ano,
repositórios e linguagens). O workflow [`.github/workflows/profile-cards.yml`](../.github/workflows/profile-cards.yml)
roda todos os dias e commita o resultado em `profile/cards/`. Sem `GITHUB_TOKEN` o script
falha de propósito: nenhum número é inventado.

Fontes: [Bricolage Grotesque](https://fonts.google.com/specimen/Bricolage+Grotesque) e
[Fragment Mono](https://fonts.google.com/specimen/Fragment+Mono), ambas sob a SIL Open Font License.
