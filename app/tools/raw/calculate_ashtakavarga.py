#!/usr/bin/env python3
"""
Calculate Ashtakavarga (Eight-fold Division Points System)

Ashtakavarga is a predictive method in Vedic astrology that assigns points (bindus)
to each house based on the positions of planets. Higher points indicate favorable results.

Usage:
    python3 calculate_ashtakavarga.py --date 1984-09-16 --time 04:04:00 --lat 27.5962 --lon 78.0514
    python3 calculate_ashtakavarga.py --date 1984-09-16 --time 04:04:00 --lat 27.5962 --lon 78.0514 --planet sun
    python3 calculate_ashtakavarga.py --date 1984-09-16 --time 04:04:00 --lat 27.5962 --lon 78.0514 --planet all
"""

import argparse
from datetime import datetime
import panchang as p

# Ashtakavarga rules: Each planet gives points to specific houses from different reference points
# Format: {planet: {reference_point: [houses that get points]}}

ASHTAKAVARGA_RULES = {
    'Sun': {
        'Sun': [1, 2, 4, 7, 8, 9, 10, 11],      # Houses from Sun that get points
        'Moon': [3, 6, 10, 11],
        'Mars': [1, 2, 4, 7, 8, 9, 10, 11],
        'Mercury': [3, 5, 6, 9, 10, 11, 12],
        'Jupiter': [5, 6, 9, 11],
        'Venus': [6, 7, 12],
        'Saturn': [1, 2, 4, 7, 8, 9, 10, 11],
        'Lagna': [3, 4, 6, 10, 11, 12]
    },
    'Moon': {
        'Sun': [3, 6, 7, 8, 10, 11],
        'Moon': [1, 3, 6, 7, 10, 11],
        'Mars': [2, 3, 5, 6, 9, 10, 11],
        'Mercury': [1, 3, 4, 5, 7, 8, 10, 11],
        'Jupiter': [1, 4, 7, 8, 10, 11, 12],
        'Venus': [3, 4, 5, 7, 9, 10, 11],
        'Saturn': [3, 5, 6, 11],
        'Lagna': [3, 6, 7, 8, 10, 11]
    },
    'Mars': {
        'Sun': [3, 5, 6, 10, 11],
        'Moon': [3, 6, 11],
        'Mars': [1, 2, 4, 7, 8, 10, 11],
        'Mercury': [3, 5, 6, 11],
        'Jupiter': [6, 10, 11, 12],
        'Venus': [6, 8, 11, 12],
        'Saturn': [1, 4, 7, 8, 9, 10, 11],
        'Lagna': [1, 3, 6, 10, 11]
    },
    'Mercury': {
        'Sun': [5, 6, 9, 11, 12],
        'Moon': [2, 4, 6, 8, 10, 11],
        'Mars': [1, 2, 4, 7, 8, 9, 10, 11],
        'Mercury': [1, 3, 5, 6, 9, 10, 11, 12],
        'Jupiter': [6, 8, 11, 12],
        'Venus': [1, 2, 3, 4, 5, 8, 9, 11],
        'Saturn': [1, 2, 4, 7, 8, 9, 10, 11],
        'Lagna': [1, 2, 4, 6, 8, 10, 11]
    },
    'Jupiter': {
        'Sun': [1, 2, 3, 4, 7, 8, 9, 10, 11],
        'Moon': [2, 5, 7, 9, 11],
        'Mars': [1, 2, 4, 7, 8, 10, 11],
        'Mercury': [1, 2, 4, 5, 6, 9, 10, 11],
        'Jupiter': [1, 2, 3, 4, 7, 8, 10, 11],
        'Venus': [2, 5, 6, 9, 10, 11],
        'Saturn': [3, 5, 6, 12],
        'Lagna': [1, 2, 4, 5, 6, 7, 9, 10, 11]
    },
    'Venus': {
        'Sun': [8, 11, 12],
        'Moon': [1, 2, 3, 4, 5, 8, 9, 11, 12],
        'Mars': [3, 4, 6, 9, 11, 12],
        'Mercury': [3, 5, 6, 9, 11],
        'Jupiter': [5, 8, 9, 10, 11],
        'Venus': [1, 2, 3, 4, 5, 8, 9, 10, 11],
        'Saturn': [3, 4, 5, 8, 9, 10, 11],
        'Lagna': [1, 2, 3, 4, 5, 8, 9, 11, 12]
    },
    'Saturn': {
        'Sun': [1, 2, 4, 7, 8, 10, 11],
        'Moon': [3, 6, 11],
        'Mars': [3, 5, 6, 10, 11, 12],
        'Mercury': [6, 8, 9, 10, 11, 12],
        'Jupiter': [5, 6, 11, 12],
        'Venus': [6, 11, 12],
        'Saturn': [3, 5, 6, 11],
        'Lagna': [1, 3, 4, 6, 10, 11]
    }
}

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
    return distance + 1

def calculate_planet_ashtakavarga(planet_positions, planet_name, lagna_sign):
    """
    Calculate Ashtakavarga for a specific planet

    Args:
        planet_positions: Dictionary of planet names to their sign positions
        planet_name: Name of the planet to calculate Ashtakavarga for
        lagna_sign: Ascendant sign index

    Returns:
        Dictionary of house numbers (1-12) to their point counts
    """
    if planet_name not in ASHTAKAVARGA_RULES:
        return {}

    # Initialize all houses with 0 points
    house_points = {i: 0 for i in range(1, 13)}

    # Get the rules for this planet
    rules = ASHTAKAVARGA_RULES[planet_name]

    # For each reference point (planet or lagna)
    for reference, beneficial_houses in rules.items():
        if reference == 'Lagna':
            reference_sign = lagna_sign
        else:
            if reference not in planet_positions:
                continue
            reference_sign = planet_positions[reference]

        # Add points to beneficial houses from this reference
        for beneficial_house in beneficial_houses:
            # Calculate which sign this beneficial house falls in
            target_sign = (reference_sign + beneficial_house - 1) % 12

            # Convert sign to house number (1-12) from the planet's perspective
            house_num = calculate_house_distance(planet_positions[planet_name], target_sign)
            house_points[house_num] += 1

    return house_points

def calculate_sarvashtakavarga(planet_positions, lagna_sign):
    """
    Calculate Sarvashtakavarga (combined Ashtakavarga of all planets)

    Args:
        planet_positions: Dictionary of planet names to their sign positions
        lagna_sign: Ascendant sign index

    Returns:
        Dictionary of house numbers (1-12) to their total point counts
    """
    # Initialize all houses with 0 points
    total_points = {i: 0 for i in range(1, 13)}

    # Calculate and sum up Ashtakavarga for each planet
    planets_to_calculate = ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn']

    for planet in planets_to_calculate:
        if planet in planet_positions:
            planet_av = calculate_planet_ashtakavarga(planet_positions, planet, lagna_sign)
            for house, points in planet_av.items():
                total_points[house] += points

    return total_points

def get_strength_category(points, max_points):
    """Categorize strength based on points"""
    percentage = (points / max_points) * 100
    if percentage >= 75:
        return "Very Strong ⭐⭐⭐⭐"
    elif percentage >= 50:
        return "Strong ⭐⭐⭐"
    elif percentage >= 25:
        return "Average ⭐⭐"
    else:
        return "Weak ⭐"

def display_ashtakavarga(dt, lat, lon, planet_filter='all'):
    """Display Ashtakavarga calculations"""

    # Set location
    geopos = (lon, lat, 0)
    p.set_geopos(geopos)

    # Calculate Panchang to get planet positions
    kalas, events, planets, houses, festivals = p.panchang(dt, 'en', whole_date=False)

    # Extract planet positions (sign indices)
    planet_positions = {}
    lagna_sign = get_sign_from_longitude(planets[0].longitude)  # Ascendant

    # Map planets to their signs
    planet_map = {
        1: 'Sun',
        2: 'Moon',
        3: 'Mars',
        4: 'Mercury',
        5: 'Jupiter',
        6: 'Venus',
        7: 'Saturn'
    }

    for idx, name in planet_map.items():
        planet_positions[name] = get_sign_from_longitude(planets[idx].longitude)

    # Display header
    print(f"\n{'='*120}")
    print(f"{'ASHTAKAVARGA (EIGHT-FOLD DIVISION POINTS SYSTEM)':^120}")
    print(f"{'='*120}")

    print(f"\n📅 Date/Time: {dt.strftime('%A, %B %d, %Y at %I:%M %p')}")
    print(f"📍 Location: {lat:.4f}°N, {lon:.4f}°E")
    print(f"🏠 Ascendant (Lagna): {get_sign_name(lagna_sign)}")

    # Display planetary positions
    print(f"\n{'='*120}")
    print(f"{'PLANETARY POSITIONS':^120}")
    print(f"{'='*120}\n")
    print(f"{'Planet':<15} {'Sign':<20} {'Sign Number':<15}")
    print("-" * 120)
    for name, sign_idx in planet_positions.items():
        print(f"{name:<15} {get_sign_name(sign_idx):<20} {sign_idx + 1:<15}")

    planets_to_show = []
    if planet_filter == 'all':
        planets_to_show = ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn', 'Sarvashtakavarga']
    elif planet_filter.lower() == 'sarvashtakavarga':
        planets_to_show = ['Sarvashtakavarga']
    else:
        # Capitalize first letter
        planet_name = planet_filter.capitalize()
        if planet_name in planet_positions:
            planets_to_show = [planet_name]

    for planet_name in planets_to_show:
        if planet_name == 'Sarvashtakavarga':
            print(f"\n{'='*120}")
            print(f"{'SARVASHTAKAVARGA (COMBINED POINTS OF ALL PLANETS)':^120}")
            print(f"{'='*120}\n")
            av_points = calculate_sarvashtakavarga(planet_positions, lagna_sign)
            max_possible = 8 * 7  # 8 reference points × 7 planets
        else:
            print(f"\n{'='*120}")
            print(f"{planet_name.upper() + ' ASHTAKAVARGA':^120}")
            print(f"{'='*120}\n")
            av_points = calculate_planet_ashtakavarga(planet_positions, planet_name, lagna_sign)
            max_possible = 8  # 8 reference points

        # Display table
        print(f"{'House':<10} {'Sign':<20} {'Points (Bindus)':<20} {'Strength':<30}")
        print("-" * 120)

        total_points = 0
        for house in range(1, 13):
            # Calculate which sign this house falls in
            target_sign = (planet_positions.get(planet_name, lagna_sign) + house - 1) % 12
            sign_name = get_sign_name(target_sign)
            points = av_points.get(house, 0)
            total_points += points

            if planet_name == 'Sarvashtakavarga':
                strength = get_strength_category(points, max_possible)
            else:
                strength = get_strength_category(points, max_possible)

            print(f"{house:<10} {sign_name:<20} {points:<20} {strength:<30}")

        print("-" * 120)
        print(f"{'TOTAL':<10} {'':<20} {total_points:<20}")

        # Interpretation
        print(f"\n📊 INTERPRETATION:")
        if planet_name == 'Sarvashtakavarga':
            print(f"   • Total Sarvashtakavarga points: {total_points}/337 possible")
            print(f"   • Houses with 25+ points are very favorable")
            print(f"   • Houses with <20 points may face challenges")
            print(f"   • These points indicate overall strength of houses in the chart")
        else:
            print(f"   • Total {planet_name} Ashtakavarga points: {total_points}/{max_possible * 12} possible")
            print(f"   • Houses with 5+ points get strong {planet_name} support")
            print(f"   • Houses with 0-2 points may be weak for {planet_name} matters")
            print(f"   • Higher points = Better results related to {planet_name}")

    print(f"\n{'='*120}\n")

    # Summary recommendations
    if planet_filter == 'all' or planet_filter.lower() == 'sarvashtakavarga':
        print(f"{'='*120}")
        print(f"{'GENERAL RECOMMENDATIONS':^120}")
        print(f"{'='*120}\n")
        print("📖 How to use Ashtakavarga:")
        print("   1. Sarvashtakavarga shows overall house strength")
        print("   2. Individual planet Ashtakavargas show specific significations:")
        print("      • Sun: Career, authority, father, health")
        print("      • Moon: Mind, emotions, mother, public")
        print("      • Mars: Energy, siblings, property, courage")
        print("      • Mercury: Intelligence, business, communication")
        print("      • Jupiter: Wisdom, children, wealth, luck")
        print("      • Venus: Marriage, luxuries, arts, vehicles")
        print("      • Saturn: Longevity, discipline, service, obstacles")
        print("   3. During transit, when a planet crosses houses with high bindus,")
        print("      it gives better results")
        print("   4. Use for timing - favorable periods when planets transit high-point houses")
        print(f"\n{'='*120}\n")

def main():
    parser = argparse.ArgumentParser(
        description='Calculate Ashtakavarga (Eight-fold Division Points)',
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
    parser.add_argument('--planet', type=str, default='all',
                       help='Planet to calculate: sun, moon, mars, mercury, jupiter, venus, saturn, sarvashtakavarga, or all (default: all)')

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

    # Display Ashtakavarga
    display_ashtakavarga(dt, args.lat, args.lon, args.planet)

if __name__ == "__main__":
    main()