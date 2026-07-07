#!/usr/bin/env python3
"""
Generate All Divisional Charts (Vargas)

Creates all major divisional charts used in Vedic Astrology:
- D1 (Rashi): Birth chart
- D2 (Hora): Wealth
- D3 (Drekkana): Siblings
- D4 (Chaturthamsha): Property
- D7 (Saptamsha): Children
- D9 (Navamsa): Spouse/Dharma
- D10 (Dasamsa): Career
- D12 (Dwadasamsa): Parents
- D16 (Shodasamsa): Vehicles
- D20 (Vimsamsa): Spiritual practices
- D24 (Chaturvimsamsa): Education
- D27 (Bhamsa): Strengths/Weaknesses
- D30 (Trisamsa): Evils/Misfortunes
- D40 (Khavedamsa): Maternal legacy
- D45 (Akshavedamsa): Paternal legacy
- D60 (Shashtiamsa): Past life karma

Usage:
    python3 generate_all_charts.py --date 1986-09-16 --time 04:04:00 --lat 27.5962 --lon 78.0514
    python3 generate_all_charts.py --chart D9  # Generate only Navamsa
    python3 generate_all_charts.py --chart all  # Generate all charts (default)
"""

import argparse
from datetime import datetime
import panchang as p

def decimal_to_dms(decimal_degrees):
    """Convert decimal degrees to degrees, minutes, seconds"""
    degrees = int(decimal_degrees)
    decimal_minutes = (decimal_degrees - degrees) * 60
    minutes = int(decimal_minutes)
    seconds = (decimal_minutes - minutes) * 60
    return degrees, minutes, seconds

def get_sign_name(sign_index, lang='en'):
    """Get sign name by index"""
    sign_names = [
        "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
        "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"
    ]
    if lang == 'hi':
        return p.RASHI_NAMES_SHORT.name(sign_index, 'hi')
    return sign_names[sign_index]

def calculate_divisional_position(longitude, division):
    """
    Calculate divisional chart position

    Args:
        longitude: Absolute longitude (0-360)
        division: Division number (2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27, 30, 40, 45, 60)

    Returns:
        tuple: (sign_index, degrees_in_sign, sign_name)
    """
    # D1 is just the regular position
    if division == 1:
        sign_index = int(longitude / 30)
        degrees_in_sign = longitude % 30
        return sign_index, degrees_in_sign

    # Get the base sign
    rashi = int(longitude / 30)
    degrees_in_rashi = longitude % 30

    # Check if odd or even sign
    is_odd_sign = (rashi % 2 == 0)  # Aries=0 (odd), Taurus=1 (even), etc.

    # Calculate which sub-division we're in
    part_size = 30.0 / division
    part_number = int(degrees_in_rashi / part_size)

    # Calculate the divisional sign
    if division == 2:  # Hora (D2)
        # Odd signs: Sun hora first, Moon hora second
        # Even signs: Moon hora first, Sun hora second
        if is_odd_sign:
            divisional_sign = 4 if part_number == 0 else 3  # Leo or Cancer
        else:
            divisional_sign = 3 if part_number == 0 else 4  # Cancer or Leo

    elif division == 3:  # Drekkana (D3)
        # Start from same sign, then 5th, then 9th
        divisional_sign = (rashi + part_number * 4) % 12

    elif division == 4:  # Chaturthamsha (D4)
        # Odd signs: Aries, Cancer, Libra, Capricorn
        # Even signs: Same but different order
        if is_odd_sign:
            divisional_sign = (part_number * 3) % 12
        else:
            divisional_sign = (9 + part_number * 3) % 12

    elif division == 7:  # Saptamsha (D7)
        # Start from same sign
        divisional_sign = (rashi + part_number) % 12

    elif division == 9:  # Navamsa (D9)
        # Start from same sign
        divisional_sign = (rashi + part_number) % 12

    elif division == 10:  # Dasamsa (D10)
        # Odd signs: Start from same sign
        # Even signs: Start from 9th sign
        if is_odd_sign:
            divisional_sign = (rashi + part_number) % 12
        else:
            divisional_sign = (rashi + 8 + part_number) % 12

    elif division == 12:  # Dwadasamsa (D12)
        # Start from same sign
        divisional_sign = (rashi + part_number) % 12

    elif division == 16:  # Shodasamsa (D16)
        # Movable signs: Start from Aries
        # Fixed signs: Start from Leo
        # Dual signs: Start from Sagittarius
        movable = [0, 3, 6, 9]  # Aries, Cancer, Libra, Capricorn
        fixed = [1, 4, 7, 10]   # Taurus, Leo, Scorpio, Aquarius
        dual = [2, 5, 8, 11]    # Gemini, Virgo, Sagittarius, Pisces

        if rashi in movable:
            divisional_sign = part_number % 12
        elif rashi in fixed:
            divisional_sign = (4 + part_number) % 12
        else:  # dual
            divisional_sign = (8 + part_number) % 12

    elif division == 20:  # Vimsamsa (D20)
        # Odd signs: Start from Aries (movable)
        # Even signs: Start from Sagittarius (dual)
        if is_odd_sign:
            divisional_sign = part_number % 12
        else:
            divisional_sign = (8 + part_number) % 12

    elif division == 24:  # Chaturvimsamsa (D24)
        # Odd signs: Start from Leo
        # Even signs: Start from Cancer
        if is_odd_sign:
            divisional_sign = (4 + part_number) % 12
        else:
            divisional_sign = (3 + part_number) % 12

    elif division == 27:  # Bhamsa (D27)
        # Start from same sign
        divisional_sign = (rashi + part_number) % 12

    elif division == 30:  # Trisamsa (D30)
        # Complex calculation based on groups of degrees
        if degrees_in_rashi < 5:
            divisional_sign = (rashi + 4) % 12 if is_odd_sign else (rashi + 10) % 12
        elif degrees_in_rashi < 10:
            divisional_sign = (rashi + 8) % 12 if is_odd_sign else (rashi + 2) % 12
        elif degrees_in_rashi < 18:
            divisional_sign = (rashi + 0) % 12 if is_odd_sign else (rashi + 6) % 12
        elif degrees_in_rashi < 25:
            divisional_sign = (rashi + 6) % 12 if is_odd_sign else (rashi + 0) % 12
        else:
            divisional_sign = (rashi + 10) % 12 if is_odd_sign else (rashi + 8) % 12

    elif division == 40:  # Khavedamsa (D40)
        # Odd signs: Start from Aries
        # Even signs: Start from Libra
        if is_odd_sign:
            divisional_sign = part_number % 12
        else:
            divisional_sign = (6 + part_number) % 12

    elif division == 45:  # Akshavedamsa (D45)
        # Odd signs: Start from same sign
        # Even signs: Start from same sign
        divisional_sign = (rashi + part_number) % 12

    elif division == 60:  # Shashtiamsa (D60)
        # Start from same sign
        divisional_sign = (rashi + part_number) % 12

    else:
        # Generic calculation for other divisions
        divisional_sign = (rashi + part_number) % 12

    # Calculate degrees within the divisional sign
    # Each division covers part_size degrees, map to 0-30
    position_in_part = degrees_in_rashi % part_size
    divisional_degrees = (position_in_part / part_size) * 30

    return divisional_sign, divisional_degrees

def format_divisional_position(longitude, division, lang='en'):
    """Format position in divisional chart"""
    sign_index, degrees_in_sign = calculate_divisional_position(longitude, division)
    degrees, minutes, seconds = decimal_to_dms(degrees_in_sign)
    sign_name = get_sign_name(sign_index, lang)
    return f"{degrees:02d}° {minutes:02d}' {seconds:05.2f}\" {sign_name}"

def display_chart(dt, lat, lon, division, lang='en'):
    """Display a specific divisional chart"""

    chart_names = {
        1: "D1 - Rashi (Birth Chart)",
        2: "D2 - Hora (Wealth)",
        3: "D3 - Drekkana (Siblings)",
        4: "D4 - Chaturthamsha (Property, Luck)",
        7: "D7 - Saptamsha (Children, Grandchildren)",
        9: "D9 - Navamsa (Spouse, Dharma)",
        10: "D10 - Dasamsa (Career, Profession)",
        12: "D12 - Dwadasamsa (Parents)",
        16: "D16 - Shodasamsa (Vehicles, Comforts)",
        20: "D20 - Vimsamsa (Spiritual Practices)",
        24: "D24 - Chaturvimsamsa (Education, Learning)",
        27: "D27 - Bhamsa (Strengths & Weaknesses)",
        30: "D30 - Trisamsa (Evils & Misfortunes)",
        40: "D40 - Khavedamsa (Maternal Legacy)",
        45: "D45 - Akshavedamsa (Paternal Legacy)",
        60: "D60 - Shashtiamsa (Past Life Karma)"
    }

    # Set location
    geopos = (lon, lat, 0)
    p.set_geopos(geopos)

    # Calculate Panchang to get planet positions
    kalas, events, planets, houses, festivals = p.panchang(dt, lang, whole_date=False)

    # Display header
    print(f"\n{'='*100}")
    print(f"{chart_names.get(division, f'D{division} Chart'):^100}")
    print(f"{'='*100}")

    print(f"\n📅 Date/Time: {dt.strftime('%A, %B %d, %Y at %I:%M %p')}")
    print(f"📍 Location: {lat:.4f}°N, {lon:.4f}°E")
    print(f"🌐 Language: {'English' if lang == 'en' else 'Hindi'}")
    print(f"📊 Division: {division} ({chart_names.get(division, 'Unknown')})")

    # Display divisional positions
    print(f"\n{'='*100}")
    print(f"{'PLANETARY POSITIONS IN ' + chart_names.get(division, f'D{division}'):^100}")
    print(f"{'='*100}\n")

    if division == 1:
        # For D1, show regular positions
        print(f"{'Planet':<18} {'Absolute Long.':<18} {'Sign Position':<30} {'Nakshatra':<20}")
    else:
        # For other charts, show divisional positions
        print(f"{'Planet':<18} {'D1 Sign':<20} {'D{} Position':<30} {'D{} Sign Index':<15}".format(division, division))

    print("=" * 100)

    for planet in planets:
        name = planet.planet(lang)[:17]

        if division == 1:
            # Show regular D1 positions
            abs_long = f"{planet.longitude:.6f}°"
            sign_index = int(planet.longitude / 30)
            degrees_in_sign = planet.longitude % 30
            deg, min, sec = decimal_to_dms(degrees_in_sign)
            sign_name = get_sign_name(sign_index, lang)
            sign_pos = f"{deg:02d}° {min:02d}' {sec:05.2f}\" {sign_name}"
            nakshatra = planet.nakshatra.name(lang)[:19]

            print(f"{name:<18} {abs_long:<18} {sign_pos:<30} {nakshatra:<20}")
        else:
            # Show divisional positions
            d1_sign = planet.rashi.name(lang)[:18]
            div_pos = format_divisional_position(planet.longitude, division, lang)
            div_sign_idx, _ = calculate_divisional_position(planet.longitude, division)

            print(f"{name:<18} {d1_sign:<20} {div_pos:<30} {div_sign_idx:<15}")

    # Show divisional Ascendant
    print(f"\n{'='*100}")
    print(f"{'DIVISIONAL ASCENDANT (LAGNA)':^100}")
    print(f"{'='*100}\n")

    lagna = planets[0]  # First planet is Ascendant
    lagna_long = lagna.longitude

    if division == 1:
        sign_index = int(lagna_long / 30)
        degrees_in_sign = lagna_long % 30
        deg, min, sec = decimal_to_dms(degrees_in_sign)
        sign_name = get_sign_name(sign_index, lang)
        print(f"  D1 Lagna: {deg:02d}° {min:02d}' {sec:05.2f}\" {sign_name}")
    else:
        div_sign_idx, div_degrees = calculate_divisional_position(lagna_long, division)
        deg, min, sec = decimal_to_dms(div_degrees)
        sign_name = get_sign_name(div_sign_idx, lang)
        print(f"  D1 Lagna: {lagna.rashi.name(lang)}")
        print(f"  D{division} Lagna: {deg:02d}° {min:02d}' {sec:05.2f}\" {sign_name}")

    print(f"\n{'='*100}\n")

def display_all_charts(dt, lat, lon, lang='en'):
    """Display all divisional charts"""
    divisions = [1, 2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27, 30, 40, 45, 60]

    for division in divisions:
        display_chart(dt, lat, lon, division, lang)
        print("\n")

def display_chart_summary(dt, lat, lon, lang='en'):
    """Display summary of all charts showing sign placements"""

    # Set location
    geopos = (lon, lat, 0)
    p.set_geopos(geopos)

    # Calculate Panchang to get planet positions
    kalas, events, planets, houses, festivals = p.panchang(dt, lang, whole_date=False)

    divisions = [1, 2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27, 30, 40, 45, 60]

    print(f"\n{'='*100}")
    print(f"{'DIVISIONAL CHARTS SUMMARY - SIGN PLACEMENTS':^100}")
    print(f"{'='*100}")

    print(f"\n📅 Date/Time: {dt.strftime('%A, %B %d, %Y at %I:%M %p')}")
    print(f"📍 Location: {lat:.4f}°N, {lon:.4f}°E\n")

    # Create header
    header = f"{'Planet':<12}"
    for div in divisions:
        header += f" D{div:<4}"
    print(header)
    print("=" * 100)

    # Display each planet's positions across all charts
    for planet in planets[:10]:  # First 10 planets
        name = planet.planet(lang)[:11]
        row = f"{name:<12}"

        for division in divisions:
            sign_idx, _ = calculate_divisional_position(planet.longitude, division)
            sign_abbr = get_sign_name(sign_idx, 'en')[:3]  # First 3 letters
            row += f" {sign_abbr:<4}"

        print(row)

    print(f"\n{'='*100}")
    print("\nSign Abbreviations:")
    signs = ["Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sag", "Cap", "Aqu", "Pis"]
    for i, sign in enumerate(signs):
        print(f"  {sign} = {get_sign_name(i, 'en')}", end="  ")
        if (i + 1) % 4 == 0:
            print()
    print(f"\n{'='*100}\n")

def main():
    parser = argparse.ArgumentParser(
        description='Generate all divisional charts (Vargas) in Vedic Astrology',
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
    parser.add_argument('--chart', type=str, default='all',
                       help='Chart to display: D1, D2, D3, D4, D7, D9, D10, D12, D16, D20, D24, D27, D30, D40, D45, D60, all, or summary')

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

    # Display charts
    if args.chart.lower() == 'all':
        display_all_charts(dt, args.lat, args.lon, args.lang)
    elif args.chart.lower() == 'summary':
        display_chart_summary(dt, args.lat, args.lon, args.lang)
    elif args.chart.upper().startswith('D'):
        try:
            division = int(args.chart[1:])
            if division in [1, 2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27, 30, 40, 45, 60]:
                display_chart(dt, args.lat, args.lon, division, args.lang)
            else:
                print(f"Error: D{division} chart not supported.")
                print("Supported charts: D1, D2, D3, D4, D7, D9, D10, D12, D16, D20, D24, D27, D30, D40, D45, D60")
        except ValueError:
            print(f"Error: Invalid chart format '{args.chart}'. Use D1, D2, etc.")
    else:
        print(f"Error: Unknown chart '{args.chart}'. Use 'all', 'summary', or D1, D2, etc.")

if __name__ == "__main__":
    main()