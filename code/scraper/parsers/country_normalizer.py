"""Normalisation des localisations TripAdvisor vers code ISO 2 lettres.

Sprint 3 — couverture enrichie (~80 villes/alias + pycountry fallback).
"""

import pycountry

# Alias pays courants
COUNTRY_ALIASES: dict[str, str] = {
    "UK": "GB", "United Kingdom": "GB", "England": "GB", "Scotland": "GB", "Wales": "GB",
    "USA": "US", "United States": "US", "U.S.A.": "US", "U.S.": "US", "US": "US",
    "Etats-Unis": "US", "Estados Unidos": "US",
    "South Korea": "KR", "Korea": "KR", "Coree": "KR", "Corea": "KR",
    "Czech Republic": "CZ", "Czechia": "CZ",
    "UAE": "AE", "United Arab Emirates": "AE",
    "Ivory Coast": "CI", "Cote d'Ivoire": "CI",
    "Russia": "RU", "Russie": "RU",
    "The Netherlands": "NL", "Netherlands": "NL", "Holland": "NL", "Pays-Bas": "NL",
    "Allemagne": "DE", "Germany": "DE",
    "Espagne": "ES", "Spain": "ES",
    "Italie": "IT", "Italy": "IT",
    "Japon": "JP", "Japan": "JP",
    "Chine": "CN", "China": "CN",
    "Bresil": "BR", "Brazil": "BR", "Brasil": "BR",
    "Mexique": "MX", "Mexico": "MX",
    "Maroc": "MA", "Morocco": "MA",
    "Tunisie": "TN", "Tunisia": "TN",
    "Algerie": "DZ", "Algeria": "DZ",
    "Egypte": "EG", "Egypt": "EG",
    "Turquie": "TR", "Turkey": "TR", "Turkiye": "TR",
    "Inde": "IN", "India": "IN",
    "Suisse": "CH", "Switzerland": "CH",
    "Belgique": "BE", "Belgium": "BE",
    "Autriche": "AT", "Austria": "AT",
    "Pologne": "PL", "Poland": "PL",
    "Roumanie": "RO", "Romania": "RO",
    "Suede": "SE", "Sweden": "SE",
    "Norvege": "NO", "Norway": "NO",
    "Danemark": "DK", "Denmark": "DK",
    "Finlande": "FI", "Finland": "FI",
    "Grece": "GR", "Greece": "GR",
    "Portugal": "PT",
    "Irlande": "IE", "Ireland": "IE",
    "Ecosse": "GB",
    "Angleterre": "GB",
}

# Villes majeures → pays (quand TripAdvisor affiche juste la ville sans pays)
CITY_MAP: dict[str, str] = {
    # France
    "Paris": "FR", "Lyon": "FR", "Marseille": "FR", "Toulouse": "FR", "Nice": "FR",
    "Bordeaux": "FR", "Lille": "FR", "Strasbourg": "FR", "Nantes": "FR", "Montpellier": "FR",
    "Annecy": "FR", "Perpignan": "FR", "Roissy-en-France": "FR", "Courbevoie": "FR",
    # UK
    "London": "GB", "Manchester": "GB", "Birmingham": "GB", "Edinburgh": "GB",
    "Glasgow": "GB", "Liverpool": "GB", "Bristol": "GB", "Leeds": "GB", "Oxford": "GB",
    # US
    "New York": "US", "Los Angeles": "US", "Chicago": "US", "San Francisco": "US",
    "Miami": "US", "Boston": "US", "Seattle": "US", "Washington": "US", "Brooklyn": "US",
    "Houston": "US", "Dallas": "US", "Atlanta": "US", "Philadelphia": "US", "Denver": "US",
    # Spain
    "Barcelona": "ES", "Barcelone": "ES", "Madrid": "ES", "Sevilla": "ES", "Valencia": "ES",
    "Malaga": "ES", "Bilbao": "ES",
    # Italy
    "Rome": "IT", "Roma": "IT", "Milan": "IT", "Milano": "IT", "Florence": "IT",
    "Firenze": "IT", "Naples": "IT", "Napoli": "IT", "Venice": "IT", "Venezia": "IT",
    "Turin": "IT", "Torino": "IT", "Bologna": "IT",
    # Germany
    "Berlin": "DE", "Munich": "DE", "Munchen": "DE", "Hamburg": "DE", "Frankfurt": "DE",
    "Cologne": "DE", "Koln": "DE", "Stuttgart": "DE", "Dusseldorf": "DE",
    # Japan
    "Tokyo": "JP", "Osaka": "JP", "Kyoto": "JP", "Yokohama": "JP", "Sapporo": "JP",
    "Nagoya": "JP", "Kobe": "JP", "Fukuoka": "JP",
    # Morocco
    "Marrakech": "MA", "Marrakesh": "MA", "Casablanca": "MA", "Rabat": "MA",
    "Fes": "MA", "Fez": "MA", "Tangier": "MA", "Tanger": "MA", "Agadir": "MA",
    "Tetouan": "MA", "Meknes": "MA",
    # Brazil
    "Sao Paulo": "BR", "Rio de Janeiro": "BR", "Brasilia": "BR", "Salvador": "BR",
    # China
    "Beijing": "CN", "Pekin": "CN", "Shanghai": "CN", "Shenzhen": "CN", "Guangzhou": "CN",
    "Hong Kong": "HK",
    # Others
    "Moscow": "RU", "Moscou": "RU",
    "Dubai": "AE", "Abu Dhabi": "AE",
    "Sydney": "AU", "Melbourne": "AU", "Brisbane": "AU", "Perth": "AU",
    "Toronto": "CA", "Montreal": "CA", "Vancouver": "CA", "Ottawa": "CA",
    "Amsterdam": "NL", "Rotterdam": "NL", "The Hague": "NL",
    "Brussels": "BE", "Bruxelles": "BE", "Antwerp": "BE", "Ostend": "BE",
    "Zurich": "CH", "Geneva": "CH", "Geneve": "CH", "Bern": "CH", "Basel": "CH",
    "Lisbon": "PT", "Lisboa": "PT", "Porto": "PT",
    "Vienna": "AT", "Wien": "AT",
    "Prague": "CZ", "Praha": "CZ",
    "Budapest": "HU",
    "Warsaw": "PL", "Krakow": "PL", "Cracovie": "PL",
    "Copenhagen": "DK", "Copenhague": "DK",
    "Stockholm": "SE",
    "Oslo": "NO",
    "Helsinki": "FI",
    "Athens": "GR", "Athenes": "GR",
    "Istanbul": "TR",
    "Dublin": "IE",
    "Singapore": "SG", "Singapour": "SG",
    "Bangkok": "TH",
    "Seoul": "KR",
    "Taipei": "TW",
    "Mumbai": "IN", "Delhi": "IN", "New Delhi": "IN", "Bangalore": "IN",
    "Cairo": "EG", "Le Caire": "EG",
    "Tunis": "TN",
    "Algiers": "DZ", "Alger": "DZ",
    "Mexico City": "MX",
    "Buenos Aires": "AR",
    "Santiago": "CL",
    "Lima": "PE", "Bogota": "CO",
    "Cape Town": "ZA", "Johannesburg": "ZA",
    "Lagos": "NG", "Nairobi": "KE", "Accra": "GH", "Dakar": "SN",
}

# Etats US / provinces → pays
STATE_MAP: dict[str, str] = {
    "CA": "US", "NY": "US", "TX": "US", "FL": "US", "IL": "US", "PA": "US", "OH": "US",
    "GA": "US", "NC": "US", "MI": "US", "NJ": "US", "VA": "US", "WA": "US", "AZ": "US",
    "MA": "US", "TN": "US", "IN": "US", "MO": "US", "MD": "US", "CO": "US", "MN": "US",
    "SC": "US", "AL": "US", "LA": "US", "KY": "US", "OR": "US", "OK": "US", "CT": "US",
    "UT": "US", "NV": "US", "AR": "US", "MS": "US", "KS": "US", "NM": "US", "NE": "US",
    "HI": "US", "DC": "US",
    "SP": "BR", "RJ": "BR", "MG": "BR", "BA": "BR", "RS": "BR", "PR": "BR",
    "ON": "CA", "BC": "CA", "QC": "CA", "AB": "CA",
    "NSW": "AU", "VIC": "AU", "QLD": "AU", "WA": "AU",
}


def normalize_country(location_raw: str | None) -> str | None:
    """Convertit une chaine 'Paris, France' en code ISO 2 lettres ('FR').

    Strategies (dans l'ordre) :
    1. Split par virgule, tester chaque segment depuis la fin
    2. Chaque segment : alias pays → villes connues → etats/provinces → pycountry
    3. Retourne None si rien ne matche
    """
    if not location_raw or not location_raw.strip():
        return None

    parts = [p.strip() for p in location_raw.split(",") if p.strip()]
    if not parts:
        return None

    # Essayer chaque segment en partant de la fin (le plus specifique est souvent le pays)
    for candidate in reversed(parts):
        iso = _lookup(candidate)
        if iso:
            return iso

    # Fallback : essayer le premier segment (cas "Tokyo" sans pays)
    if len(parts) == 1:
        iso = _lookup(parts[0])
        if iso:
            return iso

    return None


def _lookup(candidate: str) -> str | None:
    """Cherche le code ISO d'un nom."""
    c = candidate.strip()
    if not c:
        return None

    # 1. Alias pays
    if c in COUNTRY_ALIASES:
        return COUNTRY_ALIASES[c]

    # 2. Ville connue
    if c in CITY_MAP:
        return CITY_MAP[c]

    # 3. Etat/province (code 2 lettres)
    if len(c) == 2 and c.upper() in STATE_MAP:
        return STATE_MAP[c.upper()]

    # 4. pycountry (nom officiel)
    try:
        country = pycountry.countries.lookup(c)
        return country.alpha_2
    except LookupError:
        pass

    return None


def get_country_name(iso: str | None) -> str | None:
    """Retourne le nom anglais d'un pays depuis son code ISO."""
    if not iso:
        return None
    try:
        return pycountry.countries.lookup(iso).name
    except LookupError:
        return None
