#!/usr/bin/env python3
"""
Calculate Vedic Astrological Aspects (Drishti)

In Vedic astrology, aspects work differently than Western astrology:
- All planets aspect the 7th house from their position (100% aspect)
- Mars additionally aspects the 4th and 8th houses (100% aspect)
- Jupiter additionally aspects the 5th and 9th houses (100% aspect)
- Saturn additionally aspects the 3rd and 10th houses (100% aspect)
- Rahu and Ketu act like Saturn in terms of aspects

Usage:
    python3 calculate_aspects.py --date 1984-09-16 --time 04:04:00 --lat 27.5962 --lon 78.0514
    python3 calculate_aspects.py --date 1984-09-16 --time 04:04:00 --lat 27.5962 --lon 78.0514 --mode simple
    python3 calculate_aspects.py --date 1984-09-16 --time 04:04:00 --lat 27.5962 --lon 78.0514 --mode graded
"""

import argparse
from datetime import datetime
import panchang as p

def get_sign_from_longitude(longitude):
    """Get sign index (0-11) from absolute longitude"""
    return int(longitude / 30)

def get_sign_name(sign_index):
    """Get sign name from index"""
    sign_names = [
        "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
        "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"
    ]
    return sign_names[sign_index]

def calculate_house_distance(from_sign, to_sign):
    """Calculate house distance (1-12) from one sign to another"""
    distance = (to_sign - from_sign) % 12
    return distance + 1  # Houses are 1-indexed

def get_special_aspects(planet_name):
    """
    Get special aspects for planets that have them

    Returns: List of house numbers (in addition to the 7th house aspect all planets have)
    """
    special_aspects = {
        "Mars": [4, 8],      # Mars aspects 4th, 7th, 8th houses
        "Jupiter": [5, 9],   # Jupiter aspects 5th, 7th, 9th houses
        "Saturn": [3, 10],   # Saturn aspects 3rd, 7th, 10th houses
        "Rahu": [3, 10],     # Rahu acts like Saturn
        "Ketu": [3, 10]      # Ketu acts like Saturn
    }

    # Extract just the planet name without parentheses
    clean_name = planet_name.split('(')[0].strip()

    return special_aspects.get(clean_name, [])

def get_graded_aspect_strength(house_distance):
    """
    Get graded aspect strength based on house distance (Rashi Drishti)

    Args:
        house_distance: Distance in houses (1-12)

    Returns:
        Tuple of (strength_percentage, strength_label)
    """
    graded_strengths = {
        1: (100, "Full (100%)"),      # Same house
        4: (100, "Full (100%)"),      # 4th house
        7: (100, "Full (100%)"),      # Opposition
        10: (100, "Full (100%)"),     # 10th house
        3: (75, "Strong (75%)"),      # 3rd house
        5: (75, "Strong (75%)"),      # 5th house (trine)
        8: (75, "Strong (75%)"),      # 8th house
        11: (75, "Strong (75%)"),     # 11th house
        2: (50, "Medium (50%)"),      # 2nd house
        9: (50, "Medium (50%)"),      # 9th house (trine)
        12: (50, "Medium (50%)"),     # 12th house
        6: (25, "Weak (25%)"),        # 6th house
    }
    return graded_strengths.get(house_distance, (0, "None"))

def calculate_all_aspects(planets, mode='simple'):
    """
    Calculate all aspects between planets

    Args:
        planets: List of PlanetDetail objects
        mode: 'simple' for traditional full aspects only, 'graded' for strength-based aspects

    Returns:
        Dictionary of aspects {planet_name: [(aspected_planet, house_distance, strength)]}
    """
    aspects = {}

    # Skip Ascendant (first planet)
    for i, planet in enumerate(planets[1:], 1):
        planet_name = planet.planet('en')
        planet_sign = get_sign_from_longitude(planet.longitude)
        planet_aspects = []

        # Check which planets are aspected
        for j, other_planet in enumerate(planets[1:], 1):
            if i == j:  # Skip self
                continue

            other_name = other_planet.planet('en')
            other_sign = get_sign_from_longitude(other_planet.longitude)
            house_distance = calculate_house_distance(planet_sign, other_sign)

            if mode == 'simple':
                # Traditional Vedic aspects - only specific houses
                # All planets aspect the 7th house
                seventh_house_aspects = [7]

                # Get special aspects for this planet
                special = get_special_aspects(planet_name)
                all_aspect_houses = seventh_house_aspects + special

                if house_distance in all_aspect_houses:
                    strength = "Full (100%)"
                    planet_aspects.append({
                        'aspected_planet': other_name,
                        'aspected_sign': get_sign_name(other_sign),
                        'house_distance': house_distance,
                        'strength': strength
                    })

            else:  # graded mode
                # Graded aspects - all houses have some strength
                strength_pct, strength_label = get_graded_aspect_strength(house_distance)

                # In graded mode, special aspects get enhanced
                special = get_special_aspects(planet_name)
                if house_distance in special and strength_pct < 100:
                    strength_label = "Full (100%)"
                    strength_pct = 100

                # Only show aspects with some strength
                if strength_pct > 0:
                    planet_aspects.append({
                        'aspected_planet': other_name,
                        'aspected_sign': get_sign_name(other_sign),
                        'house_distance': house_distance,
                        'strength': strength_label
                    })

        aspects[planet_name] = planet_aspects

    return aspects

def display_aspects(dt, lat, lon, lang='en', mode='simple'):
    """Display all aspects in the chart"""

    # Set location
    geopos = (lon, lat, 0)
    p.set_geopos(geopos)

    # Calculate Panchang to get planet positions
    kalas, events, planets, houses, festivals = p.panchang(dt, lang, whole_date=False)

    # Display header
    print(f"\n{'='*100}")
    print(f"{'VEDIC ASTROLOGICAL ASPECTS (DRISHTI)':^100}")
    print(f"{'='*100}")

    print(f"\n📅 Date/Time: {dt.strftime('%A, %B %d, %Y at %I:%M %p')}")
    print(f"📍 Location: {lat:.4f}°N, {lon:.4f}°E")
    print(f"🌐 Language: {'English' if lang == 'en' else 'Hindi'}")
    print(f"📐 Aspect Mode: {'Simple (Traditional)' if mode == 'simple' else 'Graded (Rashi Drishti)'}")

    # Display planetary positions
    print(f"\n{'='*100}")
    print(f"{'PLANETARY POSITIONS':^100}")
    print(f"{'='*100}\n")

    print(f"{'Planet':<20} {'Sign':<20} {'Longitude':<20}")
    print("-" * 100)

    for planet in planets[1:]:  # Skip Ascendant
        name = planet.planet(lang)[:19]
        sign = planet.rashi.name(lang)[:19]
        longitude = f"{planet.longitude:.4f}°"
        print(f"{name:<20} {sign:<20} {longitude:<20}")

    # Calculate and display aspects
    aspects = calculate_all_aspects(planets, mode)

    print(f"\n{'='*100}")
    print(f"{'ASPECTS (DRISHTI) - WHICH PLANETS ARE ASPECTING WHICH':^100}")
    print(f"{'='*100}\n")

    if mode == 'simple':
        print("📖 ASPECT RULES (Traditional Vedic):")
        print("   • All planets aspect the 7th house from their position (100%)")
        print("   • Mars additionally aspects 4th & 8th houses (100%)")
        print("   • Jupiter additionally aspects 5th & 9th houses (100%)")
        print("   • Saturn, Rahu, Ketu additionally aspect 3rd & 10th houses (100%)")
    else:
        print("📖 ASPECT RULES (Graded Rashi Drishti):")
        print("   • Full (100%): 1st, 4th, 7th, 10th houses")
        print("   • Strong (75%): 3rd, 5th, 8th, 11th houses")
        print("   • Medium (50%): 2nd, 9th, 12th houses")
        print("   • Weak (25%): 6th house")
        print("   • Special aspects (Mars 4th/8th, Jupiter 5th/9th, Saturn/Rahu/Ketu 3rd/10th) are always Full (100%)")
    print()

    for planet_name, planet_aspects in aspects.items():
        if planet_aspects:
            print(f"\n🔵 {planet_name} ASPECTS:")
            print("-" * 80)
            for aspect in planet_aspects:
                print(f"   → {aspect['aspected_planet']:<20} in {aspect['aspected_sign']:<15} "
                      f"(House {aspect['house_distance']}, Strength: {aspect['strength']})")
        else:
            print(f"\n🔵 {planet_name} ASPECTS:")
            print("-" * 80)
            print(f"   → No aspects to other planets")

    # Display receiving aspects (who is being aspected)
    print(f"\n{'='*100}")
    print(f"{'RECEIVING ASPECTS - WHICH PLANETS ARE BEING ASPECTED BY WHICH':^100}")
    print(f"{'='*100}\n")

    # Create reverse mapping
    receiving_aspects = {}
    for planet in planets[1:]:
        receiving_aspects[planet.planet('en')] = []

    for aspecting_planet, planet_aspects in aspects.items():
        for aspect in planet_aspects:
            aspected = aspect['aspected_planet']
            receiving_aspects[aspected].append({
                'aspecting_planet': aspecting_planet,
                'house_distance': aspect['house_distance'],
                'strength': aspect['strength']
            })

    for planet_name, received in receiving_aspects.items():
        if received:
            print(f"\n🟢 {planet_name} IS ASPECTED BY:")
            print("-" * 80)
            for asp in received:
                print(f"   ← {asp['aspecting_planet']:<20} "
                      f"(from {asp['house_distance']}th house, Strength: {asp['strength']})")
        else:
            print(f"\n🟢 {planet_name} IS ASPECTED BY:")
            print("-" * 80)
            print(f"   ← No aspects received")

    print(f"\n{'='*100}\n")

def main():
    parser = argparse.ArgumentParser(
        description='Calculate Vedic Astrological Aspects (Drishti)',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument('--date', type=str, default=None,
                       help='Date in YYYY-MM-DD format (default: today)')
    parser.add_argument('--time', type=str, default='08:30',
                       help='Time in HH:MM or HH:MM:SS format (default: 08:30)')
    parser.add_argument('--lat', type=float, default=28.7041,
                       help='Latitude (default: 28.7041 for Delhi)')
    parser.add_argument('--lon', type=float, default=77.1025,
                       help='Longitude (default: 77.1025 for Delhi)')
    parser.add_argument('--lang', type=str, default='en', choices=['en', 'hi'],
                       help='Language: en (English) or hi (Hindi)')
    parser.add_argument('--mode', type=str, default='simple', choices=['simple', 'graded'],
                       help='Aspect mode: simple (traditional full aspects only) or graded (strength-based aspects)')

    args = parser.parse_args()

    # Parse date and time
    if args.date:
        date_obj = datetime.strptime(args.date, '%Y-%m-%d').date()
    else:
        date_obj = datetime.now().date()

    # Try parsing with seconds first, then without
    try:
        time_obj = datetime.strptime(args.time, '%H:%M:%S').time()
    except ValueError:
        time_obj = datetime.strptime(args.time, '%H:%M').time()
    dt = datetime.combine(date_obj, time_obj)

    # Display aspects
    display_aspects(dt, args.lat, args.lon, args.lang, args.mode)

if __name__ == "__main__":
    main()
