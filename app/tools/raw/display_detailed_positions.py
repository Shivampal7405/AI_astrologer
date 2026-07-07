#!/usr/bin/env python3
"""
Detailed Planetary Position Display

Shows planets in traditional format: DD° MM' SS" Sign
Example: 02° 46' 00" Leo

Usage:
    python3 display_detailed_positions.py --date 1986-09-16 --time 04:04 --lat 27.5962 --lon 78.0514
"""

import argparse
from datetime import datetime
import panchang as p

def decimal_to_dms(decimal_degrees):
    """
    Convert decimal degrees to degrees, minutes, seconds

    Args:
        decimal_degrees: Decimal degrees (0-360)

    Returns:
        tuple: (degrees, minutes, seconds)
    """
    degrees = int(decimal_degrees)
    decimal_minutes = (decimal_degrees - degrees) * 60
    minutes = int(decimal_minutes)
    seconds = (decimal_minutes - minutes) * 60

    return degrees, minutes, seconds

def longitude_to_sign_position(longitude):
    """
    Convert absolute longitude to position within sign

    Args:
        longitude: Absolute longitude (0-360)

    Returns:
        tuple: (sign_index, degrees_in_sign, minutes, seconds, sign_name)
    """
    sign_index = int(longitude / 30)
    degrees_in_sign = longitude % 30

    degrees, minutes, seconds = decimal_to_dms(degrees_in_sign)

    sign_names = [
        "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
        "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"
    ]

    sign_name = sign_names[sign_index]

    return sign_index, degrees, minutes, seconds, sign_name

def format_position(longitude, lang='en'):
    """
    Format planetary position in traditional notation

    Args:
        longitude: Absolute longitude
        lang: Language ('en' or 'hi')

    Returns:
        str: Formatted position like "02° 46' 00\" Leo"
    """
    sign_index, degrees, minutes, seconds, sign_name = longitude_to_sign_position(longitude)

    if lang == 'hi':
        sign_name = p.RASHI_NAMES_SHORT.name(sign_index, 'hi')

    return f"{degrees:02d}° {minutes:02d}' {seconds:05.2f}\" {sign_name}"

def display_detailed_chart(dt, lat, lon, lang='en'):
    """Display chart with detailed positions"""

    # Set location
    geopos = (lon, lat, 0)
    p.set_geopos(geopos)

    # Calculate Panchang
    print(f"\n{'='*100}")
    print(f"{'DETAILED PLANETARY POSITIONS':^100}")
    print(f"{'='*100}")

    print(f"\n📅 Date/Time: {dt.strftime('%A, %B %d, %Y at %I:%M %p %Z')}")
    print(f"📍 Location: {lat:.4f}°N, {lon:.4f}°E")
    print(f"🌐 Language: {'English' if lang == 'en' else 'Hindi'}")
    print(f"📐 Ayanamsa: Lahiri (Sidereal Zodiac)")

    kalas, events, planets, houses, festivals = p.panchang(dt, lang, whole_date=True)

    # Display in traditional format
    print(f"\n{'='*100}")
    print(f"{'PLANETARY LONGITUDES (TRADITIONAL FORMAT)':^100}")
    print(f"{'='*100}\n")

    print(f"{'Planet':<18} {'Absolute Long.':<18} {'Sign Position':<30} {'Nakshatra':<20} {'House':<8} {'R'}")
    print("=" * 100)

    for planet in planets:
        name = planet.planet(lang)[:17]
        abs_long = f"{planet.longitude:.6f}°"
        sign_pos = format_position(planet.longitude, lang)
        nakshatra = planet.nakshatra.name(lang)[:19]
        house = str(planet.house_idx + 1)
        retro = "R" if planet.retrograde else ""

        print(f"{name:<18} {abs_long:<18} {sign_pos:<30} {nakshatra:<20} {house:<8} {retro}")

    # Display Ascendant separately with emphasis
    print(f"\n{'='*100}")
    print(f"{'ASCENDANT (LAGNA) DETAILS':^100}")
    print(f"{'='*100}\n")

    lagna = planets[0]  # First planet is Ascendant
    lagna_long = lagna.longitude
    sign_index, degrees, minutes, seconds, sign_name = longitude_to_sign_position(lagna_long)

    if lang == 'hi':
        sign_name = p.RASHI_NAMES.name(sign_index, 'hi')
    else:
        sign_name = p.RASHI_NAMES.name(sign_index, 'en')

    print(f"  Absolute Longitude  : {lagna_long:.6f}°")
    print(f"  Position in Sign    : {degrees:02d}° {minutes:02d}' {seconds:05.2f}\"")
    print(f"  Lagna Sign (Rashi)  : {sign_name}")
    print(f"  Lagna Nakshatra     : {lagna.nakshatra.name(lang)}")
    print(f"  Nakshatra Pada      : {lagna.nakshatra_pada.name(lang)}")

    # Display detailed breakdown for each planet
    print(f"\n{'='*100}")
    print(f"{'DETAILED BREAKDOWN BY PLANET':^100}")
    print(f"{'='*100}\n")

    for planet in planets:
        print(f"┌─ {planet.planet(lang).upper()} {'(RETROGRADE)' if planet.retrograde else ''}")

        sign_index, degrees, minutes, seconds, sign_name = longitude_to_sign_position(planet.longitude)

        if lang == 'hi':
            full_sign = p.RASHI_NAMES.name(sign_index, 'hi')
        else:
            full_sign = p.RASHI_NAMES.name(sign_index, 'en')

        print(f"│  Absolute Longitude : {planet.longitude:.6f}°")
        print(f"│  Sign Position      : {degrees:02d}° {minutes:02d}' {seconds:05.2f}\"")
        print(f"│  Rashi (Sign)       : {full_sign}")
        print(f"│  Nakshatra          : {planet.nakshatra.name(lang)}")
        print(f"│  Nakshatra Pada     : {planet.nakshatra_pada.name(lang)}")
        print(f"│  House Placement    : {planet.house_idx + 1}{get_house_suffix(planet.house_idx + 1)} House")
        print(f"│  House Sign         : {houses[planet.house_idx].rashi(lang)}")

        # Calculate Shadbala (rough estimate)
        if degrees < 15:
            strength = "Early degrees - Building strength"
        elif degrees >= 15:
            strength = "Mature degrees - Full strength"

        print(f"│  Degree Strength    : {strength}")

        # Special points
        if sign_index == planet.planet_idx and planet.planet_idx < 7:  # Own sign
            print(f"│  ⭐ Special Note    : In OWN SIGN (strong placement)")

        print(f"└─")
        print()

    # Display House Cusps in detail
    print(f"\n{'='*100}")
    print(f"{'HOUSE CUSPS (BHAVA MADHYA)':^100}")
    print(f"{'='*100}\n")

    print(f"{'House':<10} {'Sign':<25} {'Cusp Position':<30} {'Planets in House'}")
    print("=" * 100)

    for house in houses:
        house_num = f"{house.index + 1}{get_house_suffix(house.index + 1)}"
        sign = house.rashi(lang)[:24]

        # Calculate cusp position (using Lagna + house offset * 30)
        cusp_longitude = (lagna_long + house.index * 30) % 360
        cusp_pos = format_position(cusp_longitude, lang)[:29]

        planets_str = ', '.join(house.planet_names_short(lang)) if house.planets else '-'

        print(f"{house_num:<10} {sign:<25} {cusp_pos:<30} {planets_str}")

    # Display Nakshatra positions
    print(f"\n{'='*100}")
    print(f"{'NAKSHATRA POSITIONS':^100}")
    print(f"{'='*100}\n")

    print(f"{'Planet':<18} {'Nakshatra':<25} {'Nakshatra Lord':<20} {'Pada':<15}")
    print("=" * 100)

    nakshatra_lords = [
        "Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter",
        "Saturn", "Mercury", "Ketu", "Venus", "Sun", "Moon", "Mars",
        "Rahu", "Jupiter", "Saturn", "Mercury", "Ketu", "Venus", "Sun",
        "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"
    ]

    for planet in planets:
        name = planet.planet(lang)[:17]
        nakshatra = planet.nakshatra.name(lang)[:24]
        nakshatra_lord = nakshatra_lords[planet.nakshatra.index]
        pada = planet.nakshatra_pada.name(lang)[:14]

        print(f"{name:<18} {nakshatra:<25} {nakshatra_lord:<20} {pada:<15}")

    # Display Panchang elements
    print(f"\n{'='*100}")
    print(f"{'PANCHANG ELEMENTS (CURRENT)':^100}")
    print(f"{'='*100}\n")

    panchang_items = {}
    for kala in kalas:
        name = kala.kalaChakra.name(lang)
        if name not in panchang_items or (kala.start <= dt <= kala.end):
            panchang_items[name] = kala

    key_elements = [
        'Tithi', 'Nakshatra', 'Yoga', 'Karana', 'Day (Var)',
        'Fortnight (Paksha)', 'Purnimanta Month', 'Season (Ritu)',
        'Vikram Samvat', 'Shak Samvat'
    ]

    for elem in key_elements:
        if elem in panchang_items:
            kala = panchang_items[elem]
            value = kala.name(lang)
            if kala.start and kala.end:
                start = kala.start.strftime('%H:%M')
                end = kala.end.strftime('%H:%M')
                print(f"  {elem:<25} : {value:<30} ({start} - {end})")
            else:
                print(f"  {elem:<25} : {value}")

    print(f"\n{'='*100}\n")

def get_house_suffix(num):
    """Get ordinal suffix for house number"""
    if 10 <= num % 100 <= 20:
        suffix = 'th'
    else:
        suffix = {1: 'st', 2: 'nd', 3: 'rd'}.get(num % 10, 'th')
    return suffix

def main():
    parser = argparse.ArgumentParser(
        description='Display detailed planetary positions in traditional format',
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

    # Display detailed chart
    display_detailed_chart(dt, args.lat, args.lon, args.lang)

if __name__ == "__main__":
    main()