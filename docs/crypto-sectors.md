# Crypto sectors (asset categories)

Atlas tags assets with sectors such as `Layer 1`, `DeFi` or `Memes`. This guide
covers where those sectors come from and which ones Atlas keeps. It also covers
where they are stored, when they change, and which instruments have none.

In short:

- A sector belongs to an **asset**, not to a contract. `1000PEPEUSDT` on Binance
  is `Memes` because its base asset, `PEPE`, is `Memes`.
- Every sector comes from **CoinMarketCap tags**. Atlas keeps an allow list of
  19 of them and discards the rest.
- An instrument has sectors only if Atlas has resolved its base asset **and**
  that asset has a CoinMarketCap ID. 30 of the 56 snapshots are resolved (see
  [Exchange coverage](#exchange-coverage)).
- Venues' own sector labels are **not** used for sectors. Kraken Futures
  `category`, Extended `category`, ApeX `category` and Hyperliquid
  `perpCategories` only set an instrument's `underlying` (crypto, equity,
  commodity and so on). See [`venues.md`](venues.md#underlying-classification).

## The taxonomy

The list is defined in [`atlas/categories.py`](../atlas/categories.py) as
`ASSET_CATEGORIES` and exported as `atlas.ASSET_CATEGORIES`. Its order is the
order in which an asset's categories are listed. That order is fixed and says
nothing about which sector matters most to the asset.

| # | Category | Assets (Dec 2026) |
| --- | --- | ---: |
| 1 | `DeFi` | 1,186 |
| 2 | `Layer 1` | 140 |
| 3 | `Layer 2` | 54 |
| 4 | `Tokenized Stock` | 622 |
| 5 | `Real World Assets Protocols` | 92 |
| 6 | `Staking` | 62 |
| 7 | `Play To Earn` | 57 |
| 8 | `Generative AI` | 39 |
| 9 | `Smart Contracts` | 103 |
| 10 | `DApp` | 55 |
| 11 | `Collectibles & NFTs` | 142 |
| 12 | `Lending & Borrowing` | 32 |
| 13 | `DAO` | 84 |
| 14 | `Metaverse` | 72 |
| 15 | `Privacy` | 80 |
| 16 | `AI Agents` | 64 |
| 17 | `AI Applications` | 36 |
| 18 | `Interoperability` | 64 |
| 19 | `Memes` | 193 |

Of 2,949 registry assets, 1,811 carry at least one category. An asset can
carry several: Ethereum is `["Layer 1", "Smart Contracts"]` and Uniswap is
`["DeFi", "DAO"]`.

## Where sectors come from

1. **CMC detail.** For each CoinMarketCap ID it needs, the symbology build
   ([`integrations/symbology.py`](../integrations/symbology.py)) calls CMC's
   keyless detail endpoint
   (`api.coinmarketcap.com/data-api/v3/cryptocurrency/detail?id=<cmc_id>`). It
   does this in [`integrations/cmc_asset_details.py`](../integrations/cmc_asset_details.py).
   The response carries a `tags` list. Each tag has a `name` and a tag type
   in its `category` field (`CATEGORY`, `INDUSTRY`, `PLATFORM`, and others).
2. **Filtering.** `categories_from_cmc_tags()` keeps a tag only if:
   - its type is `CATEGORY`, or it is `Memes` with type `INDUSTRY`. CMC files
     Memes under `INDUSTRY`, and it is the only industry tag Atlas takes
     (`CMC_INDUSTRY_CATEGORIES`); **and**
   - its name is one of the 19 `ASSET_CATEGORIES`.

   Everything else is dropped silently. That includes ecosystem and portfolio
   tags, other industry tags (`Payments`) and `CATEGORY` tags outside the list
   (`Stablecoin`). Malformed tags are ignored without losing the rest. The full
   tag list is kept on the in-memory `CmcAssetDetail.tags`, which the build
   uses to classify assets, but it is not stored.
3. **Normalisation.** `Asset.__post_init__` runs `normalize_categories()`. Any
   value outside the taxonomy is removed, duplicates collapse, and the result is
   sorted into taxonomy order. The registry cannot hold an unknown category.

## Where sectors are stored

**On the asset** in [`atlas/data/symbology/assets.json`](../atlas/data/symbology/assets.json).
This is the source of truth:

```json
{"asset_id": "PEPE", "ticker": "PEPE", "name": "Pepe", "asset_class": "crypto",
 "cmc_id": 24478, "cmc_slug": "pepe", "categories": ["Memes"], ...}
```

An empty list is left out of the JSON, so an asset without a `categories` key
has no sectors.

**On every resolved instrument row** in `atlas/data/<venue>.json`, as a
denormalised copy named `category`, kept for older consumers:

```json
{"id": "1000pepeusdt", "symbol": "1000PEPE", "cmc_id": 24478,
 "category": ["Memes"], "base_asset_id": "PEPE", ...}
```

The rules for the row copy (`_write_base` in `integrations/symbology.py`):

- If the base asset has a CMC ID, the row gets `cmc_id` and `category`, which
  is always a list, even an empty one.
- If the base asset has no CMC ID (an Atlas-native reference asset), the row
  gets neither field.
- If an inferred base asset is withdrawn, both fields are removed with it.
- A venue refresh (`atlas/update.py`) never overwrites `category`. Only the
  symbology build writes it.

Prefer the asset's `categories` to the row's `category`. They always agree
after a build, but the asset is the field Atlas maintains.

The search site ([`site/build.py`](../site/build.py)) publishes the asset's
categories as `g` and shows them on the asset card.

## When sectors change

| Run | What it fetches | Effect on categories |
| --- | --- | --- |
| `daily-update` workflow (`python -m integrations.symbology`) | CMC detail for CMC IDs not yet in the registry | New assets get their categories when minted. Existing assets keep the categories they have. |
| `symbology-refresh` workflow, weekly on Sundays at 05:00 UTC (`--refresh-details`) | CMC detail for every referenced CMC ID | Every asset's categories are replaced with CMC's current tags, so retagging on CMC shows up within a week. |
| `--offline` | nothing | Rebuilds rows from stored registry facts. Categories are unchanged. |

If a detail fetch fails, that asset is skipped and keeps its stored categories.
The run does not clear them. Categories have no history: Atlas keeps only the
current set, so a backtest sees today's sectors for past dates.

## What has no sectors

- **Assets without a CoinMarketCap ID.** These are the Atlas-native reference
  assets for real-world perpetuals that CMC does not track, such as most
  equities, indices, commodities and every forex pair (about 460 assets).
- **CMC assets with no allow-listed tag.** About 650 crypto assets fall in
  this group. Examples are `USDT` (CMC tags it `Stablecoin`, which is not on the
  list) and fiat currencies.
- **Instruments whose base asset is unresolved,** including every instrument on
  a snapshot the symbology build does not cover.

Reference assets that CMC *does* track inherit the tags of CMC's
`… (Derivatives)` listing. For example, `TSLA` (the stock) is
`["DeFi", "Tokenized Stock"]` and `XAU` (gold) is `["DeFi"]`. To keep crypto
sectors only, filter on `asset_class == "crypto"`.

## Exchange coverage

Categories need a resolved `base_asset_id`, and `integrations.symbology` covers
the snapshots in `VENUE_FAMILIES`. The counts below are active (not delisted)
instruments as of December 2026.

**Covered.** Most rows have sectors:

| Snapshot | Active | With base asset | With ≥1 category |
| --- | ---: | ---: | ---: |
| `binance-spot` | 1,395 | 1,395 | 1,145 |
| `binance-futures` | 825 | 825 | 709 |
| `binance-futures-cm` | 30 | 30 | 27 |
| `bybit-spot` | 494 | 492 | 396 |
| `bybit-perps-usd` | 912 | 911 | 720 |
| `bybit-perps-coin` | 18 | 18 | 17 |
| `bybit-futures` | 46 | 46 | 42 |
| `okx-spot` | 1,253 | 1,160 | 972 |
| `okx-perps` | 568 | 567 | 505 |
| `okx-futures` | 299 | 298 | 272 |
| `bitget-spot` | 3,652 | 626 | 488 |
| `bitget-perps-usdt` | 926 | 889 | 644 |
| `bitget-perps-usdc` | 50 | 50 | 47 |
| `bitget-perps-coin` | 19 | 19 | 18 |
| `bitget-futures-coin` | 4 | 4 | 4 |
| `gateio-spot` | 2,120 | 1,541 | 1,056 |
| `gateio-perps-usdt` | 1,036 | 1,032 | 695 |
| `gateio-perps-btc` | 1 | 1 | 1 |
| `gateio-futures-usdt` | 27 | 27 | 25 |
| `coinbase-spot` | 498 | 495 | 388 |
| `hyperliquid-spot` | 361 | 133 | 96 |
| `hyperliquid-perps` | 371 | 357 | 326 |
| `aster-perps` | 585 | 585 | 498 |
| `avantis-perps` | 222 | 217 | 137 |
| `variational-perps` | 581 | 575 | 496 |
| `lighter-perps` | 218 | 214 | 192 |
| `grvt-perps` | 184 | 184 | 180 |
| `extended-perps` | 354 | 352 | 287 |
| `apex-perps` | 130 | 130 | 121 |
| `pacifica-perps` | 80 | 80 | 71 |

Venues with many RWA contracts (Avantis, Gate, Bitget perps) have a lower
category share. This is mostly the uncategorised reference assets described
above, not missing data. Bitget, Gate and Hyperliquid spot list long tails that
CMC does not track, so many of their rows have no base asset.

**Not covered.** These snapshots have no `base_asset_id` and therefore no
sectors: `bitfinex-perps`, `bitfinex-spot`, `bitstamp-perps`, `bitstamp-spot`,
`cryptocom-futures`, `cryptocom-perps`, `cryptocom-spot`, `deribit-futures`,
`deribit-perps`, `gemini-perps`, `gemini-spot`, `htx-futures-coin`,
`htx-futures-usdt`, `htx-perps-coin`, `htx-perps-usdt`, `htx-spot`,
`kraken-futures`, `kraken-perps`, `kraken-spot`, `kucoin-spot`, `mexc-perps`,
`phemex-perps`, `phemex-spot`, `poloniex-spot`, `upbit-spot` and
`whitebit-perps`.

To get sectors for one of these, match its ticker to an asset with
`sm.find_assets(ticker)` yourself. Atlas does not do this for you, because a
ticker alone does not identify an asset (see [`symbology.md`](symbology.md)).
The full fix is to add the venue to the symbology build.

## Using sectors

```python
from datetime import datetime
from atlas import ASSET_CATEGORIES, SecurityMaster

sm = SecurityMaster.load()

sm.asset("ETH").categories                               # ('Layer 1', 'Smart Contracts')
sm.base_asset("binance-futures", "1000pepeusdt").categories   # ('Memes',)
sm.assets_in_category("Memes")                           # 193 Asset objects
sm.assets_in_category("Meme")                            # ValueError: unknown asset category

# Every Hyperliquid perp on a meme coin that was live on 1 December 2026
memes = {asset.asset_id for asset in sm.assets_in_category("Memes")}
[
    (exchange, original_id)
    for exchange, original_id in sm.instruments(
        exchange="hyperliquid-perps",
        instrument_type="perpetual",
        active_at=datetime(2026, 12, 1),
    )
    if (base := sm.base_asset(exchange, original_id)) is not None
    and base.asset_id in memes
]
# [('hyperliquid-perps', 'AIXBT'), ('hyperliquid-perps', 'APE'), ...]  27 perps
```

`sm.instruments()` has no category filter. Join through `base_asset()` as shown
above. `base_asset(..., at=...)` honours ticker eras, so an instrument whose
ticker changed hands maps to the asset of that time. The categories you get are
that asset's current ones.

## Changing the taxonomy

1. Edit `ASSET_CATEGORIES` in [`atlas/categories.py`](../atlas/categories.py),
   using CMC's exact tag name. If the new tag is not of type `CATEGORY`, also add
   it to `CMC_INDUSTRY_CATEGORIES`, or extend `categories_from_cmc_tags`.
2. Update the count in `tests/test_categories.py` and add the category to this
   guide. `tests/test_crypto_sectors_doc.py` fails if it is missing.
3. Run `python -m integrations.symbology --refresh-details`, or wait for the
   weekly `symbology-refresh` workflow, so every asset is retagged.

A removed category disappears from assets the next time the registry loads,
because `normalize_categories` drops unknown values. Assets cannot override
their categories: `overrides.json` sets identity, not sectors.

[`integrations/cmc_category_metadata.py`](../integrations/cmc_category_metadata.py)
predates the asset registry. It writes `category` directly onto any snapshot row
with a `cmc_id`, using the same allow list. The symbology build has replaced it
and the scheduled workflows do not run it.
