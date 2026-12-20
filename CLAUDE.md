# Site campinasvinil.com.br

Site estático da Campinas Vinil (vinil usado, Campinas/SP). Escrito em PT-BR.

- `site/` é o que vai ao ar. É GERADO por `python3 build.py`: nunca editar `site/` à mão.
- O Netlify (projeto "campinasvinil") publica `site/` a cada push na branch `main`. Push em `main` = site no ar.
- `sync_loja.py` lê a loja Nuvemshop pública e atualiza `products.json` (preço, estoque; estoque 0 ou sumiu = `"vendido": true`). Depois rodar `build.py`.
- Disco vendido continua com página, marcado "Vendido" (SoldOut). Não apagar.
- `fotos/`: JPGs locais "NN Artista - Album - k (IMG_x).jpg". Sem foto local, o build usa as fotos da Nuvemshop.
- `videos.json`: {id do produto: id do Short do YouTube}. Vídeos ficam "Não listado" no canal @CampinasVinil.
- `posts/AAAA-MM-DD-slug.html`: posts do blog (cabeçalho `titulo:` e `resumo:` entre `---`).
- `gsc-meta.txt`: meta tag de verificação do Google Search Console. NUNCA remover.
- `base/`: cópia do site antigo usada como base da home (seções Como funciona, Gradação etc.).
- Botão Comprar = form POST para `{loja}/comprar/` com `add_to_cart=<id do produto>`.
- Não inventar fatos sobre discos: usar só o que está na descrição da Nuvemshop.
