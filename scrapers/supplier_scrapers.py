"""
Project Prism — Supplier Scrapers

Scrapes raw material supplier data from IndiaMart, TradeIndia, and Alibaba.
"""

import logging
from typing import List, Optional

import aiohttp
from bs4 import BeautifulSoup

from models import DataSource, SupplierData
from scrapers.base import BaseScraper

logger = logging.getLogger("Project Prism.scrapers.suppliers")

# Raw materials to search per category (Mosaic Wellness Brands)
# Man Matters, Be Bodywise, Little Joys, Root Labs
MATERIAL_MAP = {
    # ═══════════════════════════════════════════════════════════════
    # MAN MATTERS RAW MATERIALS
    # ═══════════════════════════════════════════════════════════════
    "mm_hair": [
        "minoxidil",
        "finasteride",
        "biotin",
        "saw palmetto extract",
        "caffeine powder",
        "ketoconazole",
        "redensyl",
        "procapil",
        "capixyl",
    ],
    "mm_beard": [
        "minoxidil",
        "biotin",
        "castor oil",
        "eucalyptus oil",
        "jojoba oil",
        "vitamin E oil",
    ],
    "mm_nutrition": [
        "creatine monohydrate",
        "whey protein isolate",
        "shilajit extract",
        "ashwagandha extract",
        "probiotics powder",
        "digestive enzymes",
        "omega 3 fish oil",
    ],
    "mm_performance": [
        "shilajit extract",
        "ashwagandha extract",
        "tribulus terrestris",
        "safed musli",
        "maca root extract",
        "L-arginine",
        "ginseng extract",
        "fenugreek extract",
    ],
    "mm_skin": [
        "niacinamide",
        "vitamin c ascorbic acid",
        "hyaluronic acid",
        "salicylic acid",
        "retinol",
        "zinc oxide",
    ],
    "mm_hygiene": [
        "charcoal activated",
        "tea tree oil",
        "zinc pyrithione",
        "menthol crystals",
        "aloe vera extract",
    ],
    # ═══════════════════════════════════════════════════════════════
    # BE BODYWISE RAW MATERIALS
    # ═══════════════════════════════════════════════════════════════
    "bw_hair": [
        "biotin",
        "keratin protein",
        "rosemary extract",
        "onion seed extract",
        "caffeine powder",
        "redensyl",
        "tea tree oil",
        "zinc pyrithione",
    ],
    "bw_body": [
        "niacinamide",
        "salicylic acid",
        "glycolic acid",
        "lactic acid",
        "ceramides",
        "hyaluronic acid",
        "aloe vera extract",
    ],
    "bw_face": [
        "vitamin c ascorbic acid",
        "retinol",
        "niacinamide",
        "alpha arbutin",
        "kojic acid",
        "hyaluronic acid",
        "peptides",
        "squalane oil",
    ],
    "bw_sun": [
        "zinc oxide",
        "titanium dioxide",
        "avobenzone",
        "octinoxate",
        "niacinamide",
        "vitamin E",
    ],
    "bw_health": [
        "magnesium glycinate",
        "iron bisglycinate",
        "folic acid",
        "collagen peptides",
        "biotin",
        "vitamin D3",
        "melatonin",
        "ashwagandha extract",
    ],
    # ═══════════════════════════════════════════════════════════════
    # LITTLE JOYS RAW MATERIALS (Kids)
    # ═══════════════════════════════════════════════════════════════
    "lj_kids": [
        "vitamin C",
        "vitamin D3",
        "zinc gluconate",
        "calcium citrate",
        "iron bisglycinate",
        "omega 3 DHA",
        "elderberry extract",
        "multivitamin premix kids",
        "pectin gelling agent",
    ],
    # ═══════════════════════════════════════════════════════════════
    # ROOT LABS RAW MATERIALS (Ayurvedic)
    # ═══════════════════════════════════════════════════════════════
    "rl_ayurveda": [
        "shilajit extract",
        "ashwagandha extract",
        "sea moss powder",
        "turmeric curcumin",
        "gokshura extract",
        "black musli",
        "inulin fiber",
    ],
    "rl_energy": [
        "shilajit extract",
        "ashwagandha extract",
        "cordyceps mushroom",
        "rhodiola rosea",
        "ginseng extract",
        "coenzyme Q10",
    ],
    # ═══════════════════════════════════════════════════════════════
    # GENERAL CATEGORIES (Cross-brand)
    # ═══════════════════════════════════════════════════════════════
    "mens_haircare": [
        "minoxidil",
        "finasteride",
        "biotin",
        "saw palmetto extract",
        "caffeine powder",
        "ketoconazole",
        "DHT blocker",
        "pumpkin seed oil",
        "rosemary oil",
        "redensyl",
    ],
    "womens_haircare": [
        "biotin",
        "keratin protein",
        "argan oil",
        "castor oil",
        "bhringraj extract",
        "amla extract",
        "folic acid",
        "iron supplement grade",
        "coconut oil virgin",
        "onion seed extract",
    ],
    "hair_loss": [
        "biotin",
        "minoxidil",
        "saw palmetto extract",
        "keratin protein",
        "argan oil",
        "castor oil",
        "caffeine powder",
        "bhringraj extract",
        "redensyl",
        "procapil",
    ],
    "mens_skincare": [
        "salicylic acid",
        "niacinamide",
        "hyaluronic acid",
        "vitamin c ascorbic acid",
        "charcoal activated",
        "tea tree oil",
        "aloe vera extract",
        "glycerin",
        "zinc oxide",
        "SPF ingredients",
    ],
    "womens_skincare": [
        "retinol",
        "hyaluronic acid",
        "vitamin c ascorbic acid",
        "niacinamide",
        "alpha arbutin",
        "kojic acid",
        "glycolic acid",
        "collagen peptides",
        "squalane oil",
        "rosehip oil",
    ],
    "acne": [
        "salicylic acid",
        "niacinamide",
        "benzoyl peroxide",
        "tea tree oil",
        "zinc oxide",
        "glycolic acid",
        "hyaluronic acid",
        "aloe vera extract",
        "azelaic acid",
        "sulfur acne",
    ],
    "skincare": [
        "hyaluronic acid",
        "niacinamide",
        "vitamin c ascorbic acid",
        "retinol",
        "glycerin",
        "aloe vera extract",
        "shea butter",
        "jojoba oil",
        "ceramides",
        "peptides",
    ],
    "mens_supplements": [
        "ashwagandha extract",
        "tribulus terrestris",
        "zinc gluconate",
        "vitamin D3",
        "omega 3 fish oil",
        "shilajit",
        "maca root extract",
        "fenugreek extract",
        "ginseng extract",
        "L-arginine",
    ],
    "womens_supplements": [
        "biotin",
        "iron bisglycinate",
        "folic acid",
        "collagen peptides",
        "evening primrose oil",
        "calcium citrate",
        "vitamin D3",
        "omega 3 fish oil",
        "inositol",
        "chaste tree berry",
    ],
    "supplements": [
        "ashwagandha extract",
        "omega 3 fish oil",
        "vitamin D3",
        "multivitamin premix",
        "probiotics powder",
        "biotin",
        "vitamin B12",
        "magnesium citrate",
        "curcumin extract",
        "coenzyme Q10",
    ],
    "wellness": [
        "ashwagandha extract",
        "turmeric curcumin",
        "moringa powder",
        "spirulina powder",
        "probiotics",
        "triphala powder",
        "giloy extract",
        "tulsi extract",
        "amla extract",
        "brahmi extract",
    ],
    "weight_management": [
        "garcinia cambogia",
        "green coffee extract",
        "green tea extract",
        "L-carnitine",
        "conjugated linoleic acid",
        "chromium picolinate",
        "apple cider vinegar powder",
        "psyllium husk",
        "konjac glucomannan",
        "forskolin",
    ],
    "sleep_stress": [
        "melatonin",
        "ashwagandha extract",
        "valerian root extract",
        "L-theanine",
        "magnesium glycinate",
        "chamomile extract",
        "GABA",
        "passionflower extract",
        "lavender extract",
        "5-HTP",
    ],
    "sexual_wellness": [
        "shilajit",
        "ashwagandha extract",
        "safed musli",
        "tribulus terrestris",
        "maca root extract",
        "ginseng extract",
        "L-arginine",
        "fenugreek extract",
        "tongkat ali",
        "horny goat weed",
    ],
}


class IndiaMartScraper(BaseScraper):
    """Scrapes supplier data from IndiaMart."""

    source = DataSource.INDIAMART
    base_url = "https://dir.indiamart.com"

    def get_search_urls(self, category: str) -> List[str]:
        materials = MATERIAL_MAP.get(category, [])
        return [
            f"{self.base_url}/search.mp?ss={m.replace(' ', '+')}"
            for m in materials
        ]

    async def scrape_reviews(self, category: str, max_pages: int = 5) -> List:
        """Not used — supplier scrapers use scrape_suppliers instead."""
        return []

    async def scrape_suppliers(
        self, category: str, session: aiohttp.ClientSession
    ) -> List[SupplierData]:
        """Scrape supplier data for raw materials in a category."""
        materials = MATERIAL_MAP.get(category, [])
        suppliers: List[SupplierData] = []

        for material in materials:
            url = f"{self.base_url}/search.mp?ss={material.replace(' ', '+')}"
            html = await self.fetch(url, session)
            if not html:
                continue

            soup = BeautifulSoup(html, "html.parser")

            for card in soup.select(".prd-card, .lst-li"):
                try:
                    name_el = card.select_one(".lcname, .company-name")
                    supplier_name = name_el.get_text(strip=True) if name_el else ""

                    price_el = card.select_one(".prc, .price")
                    price = None
                    if price_el:
                        price_text = price_el.get_text(strip=True)
                        # Extract numeric value
                        import re
                        nums = re.findall(r"[\d,]+\.?\d*", price_text.replace(",", ""))
                        if nums:
                            price = float(nums[0])

                    loc_el = card.select_one(".loc, .city-name")
                    city = loc_el.get_text(strip=True) if loc_el else ""

                    suppliers.append(
                        SupplierData(
                            source=DataSource.INDIAMART,
                            material_name=material,
                            supplier_name=supplier_name,
                            price_per_kg=price,
                            city=city,
                            country="India",
                            is_domestic=True,
                        )
                    )
                except Exception as e:
                    logger.debug(f"Error parsing IndiaMart supplier: {e}")

            logger.info(f"IndiaMart: found {len(suppliers)} suppliers for '{material}'")

        return suppliers


class TradeIndiaScraper(BaseScraper):
    """Scrapes supplier data from TradeIndia."""

    source = DataSource.TRADEINDIA
    base_url = "https://www.tradeindia.com"

    def get_search_urls(self, category: str) -> List[str]:
        materials = MATERIAL_MAP.get(category, [])
        return [
            f"{self.base_url}/search.html?keyword={m.replace(' ', '+')}"
            for m in materials
        ]

    async def scrape_reviews(self, category: str, max_pages: int = 5) -> List:
        return []

    async def scrape_suppliers(
        self, category: str, session: aiohttp.ClientSession
    ) -> List[SupplierData]:
        """Scrape supplier data from TradeIndia."""
        materials = MATERIAL_MAP.get(category, [])
        suppliers: List[SupplierData] = []

        for material in materials:
            url = f"{self.base_url}/search.html?keyword={material.replace(' ', '+')}"
            html = await self.fetch(url, session)
            if not html:
                continue

            soup = BeautifulSoup(html, "html.parser")

            for item in soup.select(".product-item, .search-result-item"):
                try:
                    name_el = item.select_one(".company-name, .seller-name")
                    supplier_name = name_el.get_text(strip=True) if name_el else ""

                    price_el = item.select_one(".price, .product-price")
                    price = None
                    if price_el:
                        import re
                        nums = re.findall(
                            r"[\d,]+\.?\d*", price_el.get_text(strip=True).replace(",", "")
                        )
                        if nums:
                            price = float(nums[0])

                    loc_el = item.select_one(".location, .city")
                    city = loc_el.get_text(strip=True) if loc_el else ""

                    suppliers.append(
                        SupplierData(
                            source=DataSource.TRADEINDIA,
                            material_name=material,
                            supplier_name=supplier_name,
                            price_per_kg=price,
                            city=city,
                            country="India",
                            is_domestic=True,
                        )
                    )
                except Exception as e:
                    logger.debug(f"Error parsing TradeIndia supplier: {e}")

        return suppliers


class AlibabaScraper(BaseScraper):
    """Scrapes supplier data from Alibaba (international)."""

    source = DataSource.ALIBABA
    base_url = "https://www.alibaba.com"

    def get_search_urls(self, category: str) -> List[str]:
        materials = MATERIAL_MAP.get(category, [])
        return [
            f"{self.base_url}/trade/search?SearchText={m.replace(' ', '+')}"
            for m in materials
        ]

    async def scrape_reviews(self, category: str, max_pages: int = 5) -> List:
        return []

    async def scrape_suppliers(
        self, category: str, session: aiohttp.ClientSession
    ) -> List[SupplierData]:
        """Scrape supplier data from Alibaba."""
        materials = MATERIAL_MAP.get(category, [])
        suppliers: List[SupplierData] = []

        for material in materials:
            url = f"{self.base_url}/trade/search?SearchText={material.replace(' ', '+')}"
            html = await self.fetch(url, session)
            if not html:
                continue

            soup = BeautifulSoup(html, "html.parser")

            for item in soup.select(".organic-list-offer-right, .J-offer-wrapper"):
                try:
                    name_el = item.select_one(".company-name a")
                    supplier_name = name_el.get_text(strip=True) if name_el else ""

                    price_el = item.select_one(".price, .J-offer-price-range")
                    price = None
                    if price_el:
                        import re
                        nums = re.findall(
                            r"[\d.]+", price_el.get_text(strip=True)
                        )
                        if nums:
                            price = float(nums[0])

                    loc_el = item.select_one(".address, .country")
                    country = loc_el.get_text(strip=True) if loc_el else "China"

                    moq_el = item.select_one(".moq, .J-offer-moq")
                    moq = moq_el.get_text(strip=True) if moq_el else None

                    suppliers.append(
                        SupplierData(
                            source=DataSource.ALIBABA,
                            material_name=material,
                            supplier_name=supplier_name,
                            price_per_kg=price,
                            country=country,
                            moq=moq,
                            is_domestic=False,
                        )
                    )
                except Exception as e:
                    logger.debug(f"Error parsing Alibaba supplier: {e}")

        return suppliers
