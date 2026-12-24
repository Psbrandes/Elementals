# Créditos da arte dos heróis

Os 7 heróis jogáveis (Brasa, Vento, Folha, Terra, Metal, Cristal e Água) são **arte original do
projeto**, CC0 (domínio público), desenhada só por código em `tools/gerar_herois.py` (esqueleto,
roupas, golpes e efeitos em `tools/herois_*.py`). Os nomes das pastas (`fire_knight` etc.) ficaram
os mesmos para não mudar o resto do jogo.

O Guardião de Gelo (inimigo) ainda usa o pacote gratuito de **chierit**, e a lista abaixo fica como
referência dos pacotes Elementals usados antes:

- Fire Knight: https://chierit.itch.io/elementals-fire-knight
- Wind Hashashin: https://chierit.itch.io/elementals-wind-hashashin
- Leaf Ranger: https://chierit.itch.io/elementals-leaf-ranger
- Ground Monk: https://chierit.itch.io/elementals-ground-monk
- Frost Guardian (Boss: Frost Guardian): https://chierit.itch.io/boss-frost-guardian
- Metal Bladekeeper: https://chierit.itch.io/elementals-metal-bladekeeper
- Crystal Mauler: https://chierit.itch.io/elementals-crystal-mauler
- Water Priestess: https://chierit.itch.io/elementals-water-priestess

Licença: Creative Commons Attribution 4.0 (CC-BY 4.0). Pode usar e editar, inclusive
comercialmente, desde que "chierit" apareça nos créditos do jogo. O autor pede para
não revender os pacotes.

Os inimigos da fase 2 reaproveitam a arte dos heróis com outra paleta (só tingidos no jogo, os
arquivos não mudam): Sombra (Wind Hashashin), Curandeira (Water Priestess) e o chefe
Corrosão (Metal Bladekeeper).

As tiras do Guardião de Gelo e dos inimigos foram geradas a partir dos PNGs originais por
`tools/pack_sprites.py` (só recorte e junção dos quadros, sem mudar a arte). As dos 7 heróis saem de
`tools/gerar_herois.py`; não rode `pack_sprites.py` com os pacotes dos heróis, ou a arte antiga volta.

# Inimigos e cenário (CraftPix)

Licença da CraftPix (https://craftpix.net/file-licenses/): pode usar em jogos, inclusive
comerciais, mas **não pode redistribuir os arquivos soltos**. Por isso o repositório do
jogo deve ficar privado.

- Inimigos (`samurai`, `samurai_commander`, `samurai_archer`): Free Samurai Pixel Art Sprite Sheets
- Faca (`demon`): Anime Demon Sprite Sheet Pixel Art Pack (Premium)
- Chefe (`witch`): Witch Pixel Character Sprite Sheets Pack (Premium)
- Cenário padrão (`assets/scenery/biomas/ferro_velho`): Dump Vector Tileset for Platformer Games (Premium)
- Os outros 4 biomas de `assets/scenery/biomas` (terra, deserto, natureza, vulcao) são arte original
  gerada por `tools/gerar_cenarios.py`.
- Flecha do Fundeiro (`assets/props/arrow.png`): do pacote dos samurais

## Som e música

- Efeitos: **400 Sounds Pack**, Chequered Ink. Uso livre, crédito não exigido, proibido revender os arquivos soltos.
- Especiais e game over: **Pixabay** (dragon-studio, yodguard, alphix), licença Pixabay (uso livre).
- Música: **8-Bit Fantasy & Adventure Music**, xDeviruchi, CC-BY-SA 4.0. Crédito obrigatório: "Music by xDeviruchi".
  Faixas: Prepare for Battle (fase), Decisive Battle (chefe), Title Theme (título).
- Originais do projeto, CC0 (domínio público): músicas `selecao`, `vitoria` e `resultado` e os efeitos
  `dodge`, `land`, `grab`, `throw`, `alert`, `block`, `counter`, `charge_ready`, `rank_up`, `go`,
  `boss_intro`, `extra_life`, `tally`, `tally_end`, `stamp`, `menu_open` e `menu_close`. Compostos e
  sintetizados do zero por `tools/gerar_audio.py`, sem amostras de terceiros.

## Arte original do projeto

- `assets/props/lamina.png` (lâmina giratória do Corrosão): CC0, desenhada pixel a pixel por
  `tools/gerar_lamina.py`.

## Efeitos visuais

- **PVFX Foundry 1.0**, Pixel VFX Studio, CC0 1.0 (domínio público). "VFX from PVFX Foundry by Pixel VFX Studio".
  Os efeitos usados ficam em `assets/vfx` (lista em `tools/pack_vfx.py`).
