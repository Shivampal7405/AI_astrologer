#!/usr/bin/env python3
"""
Calculate Vedic Astrological Dashas (Planetary Periods)

Supports:
- Vimshottari Dasha (120-year cycle)
- Yogini Dasha (36-year cycle)

Usage:
    python3 calculate_dashas.py --date 1984-09-16 --time 04:04:00 --lat 27.5962 --lon 78.0514
    python3 calculate_dashas.py --date 1984-09-16 --time 04:04:00 --lat 27.5962 --lon 78.0514 --system vimshottari
    python3 calculate_dashas.py --date 1984-09-16 --time 04:04:00 --lat 27.5962 --lon 78.0514 --level antardasha
    python3 calculate_dashas.py --date 1984-09-16 --time 04:04:00 --lat 27.5962 --lon 78.0514 --level pratyantardasha
    python3 calculate_dashas.py --date 1984-09-16 --time 04:04:00 --lat 27.5962 --lon 78.0514 --level sookshma
    python3 calculate_dashas.py --date 1984-09-16 --time 04:04:00 --lat 27.5962 --lon 78.0514 --level prana
"""

import argparse
from datetime import datetime, timedelta
from decimal import Decimal, getcontext
import panchang as p

# Set high precision for calculations
getcontext().prec = 50

# Use precise sidereal year for Vedic astrology calculations
# Vedic astrology uses sidereal (star-based) zodiac, not tropical (season-based)
DAYS_PER_YEAR = Decimal('365.256363004')  # Sidereal year (same as used in panchang.py)

# Vimshottari Dasha - 120 year cycle
VIMSHOTTARI_LORDS = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
VIMSHOTTARI_YEARS = [7, 20, 6, 10, 7, 18, 16, 19, 17]  # Years for each planet

# Nakshatra to Vimshottari Dasha Lord mapping (27 nakshatras)
NAKSHATRA_TO_VIMSHOTTARI_LORD = [
    "Ketu",    # 0 - Ashwini
    "Venus",   # 1 - Bharani
    "Sun",     # 2 - Krittika
    "Moon",    # 3 - Rohini
    "Mars",    # 4 - Mrigashira
    "Rahu",    # 5 - Ardra
    "Jupiter", # 6 - Punarvasu
    "Saturn",  # 7 - Pushya
    "Mercury", # 8 - Ashlesha
    "Ketu",    # 9 - Magha
    "Venus",   # 10 - Purva Phalguni
    "Sun",     # 11 - Uttara Phalguni
    "Moon",    # 12 - Hasta
    "Mars",    # 13 - Chitra
    "Rahu",    # 14 - Swati
    "Jupiter", # 15 - Vishakha
    "Saturn",  # 16 - Anuradha
    "Mercury", # 17 - Jyeshtha
    "Ketu",    # 18 - Mula
    "Venus",   # 19 - Purva Ashadha
    "Sun",     # 20 - Uttara Ashadha
    "Moon",    # 21 - Shravana
    "Mars",    # 22 - Dhanishtha
    "Rahu",    # 23 - Shatabhisha
    "Jupiter", # 24 - Purva Bhadrapada
    "Saturn",  # 25 - Uttara Bhadrapada
    "Mercury"  # 26 - Revati
]

# Yogini Dasha - 36 year cycle
YOGINI_LORDS = ["Mangala", "Pingala", "Dhanya", "Bhramari", "Bhadrika", "Ulka", "Siddha", "Sankata"]
YOGINI_YEARS = [1, 2, 3, 4, 5, 6, 7, 8]  # Years for each yogini

# Nakshatra to Yogini Dasha Lord mapping (cycling through 27 nakshatras)
NAKSHATRA_TO_YOGINI_LORD = [
    "Mangala",  # 0 - Ashwini
    "Pingala",  # 1 - Bharani
    "Dhanya",   # 2 - Krittika
    "Bhramari", # 3 - Rohini
    "Bhadrika", # 4 - Mrigashira
    "Ulka",     # 5 - Ardra
    "Siddha",   # 6 - Punarvasu
    "Sankata",  # 7 - Pushya
    "Mangala",  # 8 - Ashlesha
    "Pingala",  # 9 - Magha
    "Dhanya",   # 10 - Purva Phalguni
    "Bhramari", # 11 - Uttara Phalguni
    "Bhadrika", # 12 - Hasta
    "Ulka",     # 13 - Chitra
    "Siddha",   # 14 - Swati
    "Sankata",  # 15 - Vishakha
    "Mangala",  # 16 - Anuradha
    "Pingala",  # 17 - Jyeshtha
    "Dhanya",   # 18 - Mula
    "Bhramari", # 19 - Purva Ashadha
    "Bhadrika", # 20 - Uttara Ashadha
    "Ulka",     # 21 - Shravana
    "Siddha",   # 22 - Dhanishtha
    "Sankata",  # 23 - Shatabhisha
    "Mangala",  # 24 - Purva Bhadrapada
    "Pingala",  # 25 - Uttara Bhadrapada
    "Dhanya"    # 26 - Revati
]

def get_nakshatra_index(moon_longitude):
    """Get nakshatra index (0-26) from moon's longitude"""
    NAKSHATRA_SIZE = 13.333333333333334  # 360/27
    return int(moon_longitude / NAKSHATRA_SIZE)

def get_nakshatra_position(moon_longitude):
    """Get position within nakshatra (0-1) from moon's longitude"""
    NAKSHATRA_SIZE = Decimal('360') / Decimal('27')  # 13.333...
    moon_long_dec = Decimal(str(moon_longitude))
    nakshatra_index = int(moon_long_dec / NAKSHATRA_SIZE)
    position_in_nakshatra = (moon_long_dec - Decimal(nakshatra_index) * NAKSHATRA_SIZE) / NAKSHATRA_SIZE
    return float(position_in_nakshatra)

def calculate_vimshottari_dasha(birth_dt, moon_longitude, years_to_show=120):
    """
    Calculate Vimshottari Dasha periods

    Args:
        birth_dt: Birth datetime
        moon_longitude: Moon's absolute longitude (0-360)
        years_to_show: Number of years to calculate (default 120 for full cycle)

    Returns:
        List of dasha periods with start/end dates
    """
    nakshatra_index = get_nakshatra_index(moon_longitude)
    position_in_nakshatra = get_nakshatra_position(moon_longitude)

    # Get the starting dasha lord
    starting_lord = NAKSHATRA_TO_VIMSHOTTARI_LORD[nakshatra_index]
    starting_lord_index = VIMSHOTTARI_LORDS.index(starting_lord)

    # Calculate balance of first dasha with high precision
    # The proportion left in nakshatra determines how much of the dasha period remains
    total_years_for_lord = Decimal(str(VIMSHOTTARI_YEARS[starting_lord_index]))
    elapsed_proportion = Decimal(str(position_in_nakshatra))
    balance_years = float(total_years_for_lord * (Decimal('1') - elapsed_proportion))

    dashas = []
    current_date = birth_dt
    total_years_calculated = 0

    # First dasha (partial)
    balance_days = Decimal(str(balance_years)) * DAYS_PER_YEAR
    end_date = current_date + timedelta(days=float(balance_days))
    dashas.append({
        'lord': starting_lord,
        'start': current_date,
        'end': end_date,
        'years': balance_years
    })
    current_date = end_date
    total_years_calculated += balance_years

    # Subsequent full dashas
    current_lord_index = (starting_lord_index + 1) % len(VIMSHOTTARI_LORDS)

    while total_years_calculated < years_to_show:
        lord = VIMSHOTTARI_LORDS[current_lord_index]
        years = VIMSHOTTARI_YEARS[current_lord_index]

        years_dec = Decimal(str(years))
        days = years_dec * DAYS_PER_YEAR
        end_date = current_date + timedelta(days=float(days))
        dashas.append({
            'lord': lord,
            'start': current_date,
            'end': end_date,
            'years': years
        })

        current_date = end_date
        total_years_calculated += years
        current_lord_index = (current_lord_index + 1) % len(VIMSHOTTARI_LORDS)

    return dashas

def calculate_vimshottari_antardasha(mahadasha_lord, mahadasha_start, mahadasha_years):
    """
    Calculate Antardasha (sub-periods) within a Mahadasha

    Args:
        mahadasha_lord: Lord of the Mahadasha
        mahadasha_start: Start date of Mahadasha
        mahadasha_years: Duration of Mahadasha in years

    Returns:
        List of antardasha periods
    """
    antardashas = []
    lord_index = VIMSHOTTARI_LORDS.index(mahadasha_lord)
    current_date = mahadasha_start
    total_antardasha_years = Decimal(str(sum(VIMSHOTTARI_YEARS)))  # 120 years total

    for i in range(len(VIMSHOTTARI_LORDS)):
        antardasha_lord_index = (lord_index + i) % len(VIMSHOTTARI_LORDS)
        antardasha_lord = VIMSHOTTARI_LORDS[antardasha_lord_index]
        antardasha_lord_years = Decimal(str(VIMSHOTTARI_YEARS[antardasha_lord_index]))

        # Antardasha duration = (Mahadasha years × Antardasha lord years) / 120
        mahadasha_years_dec = Decimal(str(mahadasha_years))
        antardasha_years = (mahadasha_years_dec * antardasha_lord_years) / total_antardasha_years
        antardasha_days = antardasha_years * DAYS_PER_YEAR
        end_date = current_date + timedelta(days=float(antardasha_days))

        antardashas.append({
            'lord': antardasha_lord,
            'start': current_date,
            'end': end_date,
            'years': float(antardasha_years)
        })

        current_date = end_date

    return antardashas

def calculate_sub_periods(parent_lord, parent_start, parent_years, level_name="Antardasha"):
    """
    Generic function to calculate sub-periods within any parent period

    Args:
        parent_lord: Lord of the parent period
        parent_start: Start date of parent period
        parent_years: Duration of parent period in years
        level_name: Name of the subdivision level

    Returns:
        List of sub-period dictionaries
    """
    sub_periods = []
    lord_index = VIMSHOTTARI_LORDS.index(parent_lord)
    current_date = parent_start
    total_years = Decimal(str(sum(VIMSHOTTARI_YEARS)))  # 120 years

    for i in range(len(VIMSHOTTARI_LORDS)):
        sub_lord_index = (lord_index + i) % len(VIMSHOTTARI_LORDS)
        sub_lord = VIMSHOTTARI_LORDS[sub_lord_index]
        sub_lord_years = Decimal(str(VIMSHOTTARI_YEARS[sub_lord_index]))

        # Sub-period duration = (Parent years × Sub lord years) / 120
        parent_years_dec = Decimal(str(parent_years))
        sub_years = (parent_years_dec * sub_lord_years) / total_years
        sub_days = sub_years * DAYS_PER_YEAR
        end_date = current_date + timedelta(days=float(sub_days))

        sub_periods.append({
            'lord': sub_lord,
            'start': current_date,
            'end': end_date,
            'years': float(sub_years),
            'level': level_name
        })

        current_date = end_date

    return sub_periods

def calculate_yogini_dasha(birth_dt, moon_longitude, years_to_show=36):
    """
    Calculate Yogini Dasha periods

    Args:
        birth_dt: Birth datetime
        moon_longitude: Moon's absolute longitude (0-360)
        years_to_show: Number of years to calculate (default 36 for full cycle)

    Returns:
        List of dasha periods with start/end dates
    """
    nakshatra_index = get_nakshatra_index(moon_longitude)
    position_in_nakshatra = get_nakshatra_position(moon_longitude)

    # Get the starting dasha lord
    starting_lord = NAKSHATRA_TO_YOGINI_LORD[nakshatra_index]
    starting_lord_index = YOGINI_LORDS.index(starting_lord)

    # Calculate balance of first dasha with high precision
    total_years_for_lord = Decimal(str(YOGINI_YEARS[starting_lord_index]))
    elapsed_proportion = Decimal(str(position_in_nakshatra))
    balance_years = float(total_years_for_lord * (Decimal('1') - elapsed_proportion))

    dashas = []
    current_date = birth_dt
    total_years_calculated = 0

    # First dasha (partial)
    balance_days = Decimal(str(balance_years)) * DAYS_PER_YEAR
    end_date = current_date + timedelta(days=float(balance_days))
    dashas.append({
        'lord': starting_lord,
        'start': current_date,
        'end': end_date,
        'years': balance_years
    })
    current_date = end_date
    total_years_calculated += balance_years

    # Subsequent full dashas
    current_lord_index = (starting_lord_index + 1) % len(YOGINI_LORDS)

    while total_years_calculated < years_to_show:
        lord = YOGINI_LORDS[current_lord_index]
        years = YOGINI_YEARS[current_lord_index]

        years_dec = Decimal(str(years))
        days = years_dec * DAYS_PER_YEAR
        end_date = current_date + timedelta(days=float(days))
        dashas.append({
            'lord': lord,
            'start': current_date,
            'end': end_date,
            'years': years
        })

        current_date = end_date
        total_years_calculated += years
        current_lord_index = (current_lord_index + 1) % len(YOGINI_LORDS)

    return dashas

def display_dashas(dt, lat, lon, system='all', years=120, subdivision_level='mahadasha'):
    """Display dasha calculations"""

    # Set location
    geopos = (lon, lat, 0)
    p.set_geopos(geopos)

    # Calculate Panchang to get moon position
    kalas, events, planets, houses, festivals = p.panchang(dt, 'en', whole_date=False)

    # Get Moon's longitude (Moon is index 2 in planets list, after Ascendant and Sun)
    moon = planets[2]
    moon_longitude = moon.longitude
    nakshatra_index = get_nakshatra_index(moon_longitude)
    nakshatra_name = moon.nakshatra.name('en')

    # Display header
    print(f"\n{'='*120}")
    print(f"{'VEDIC ASTROLOGICAL DASHAS (PLANETARY PERIODS)':^120}")
    print(f"{'='*120}")

    print(f"\n📅 Date/Time: {dt.strftime('%A, %B %d, %Y at %I:%M %p')}")
    print(f"📍 Location: {lat:.4f}°N, {lon:.4f}°E")
    print(f"🌙 Moon: {moon_longitude:.4f}° in {moon.rashi.name('en')} - {nakshatra_name}")
    print(f"⭐ Birth Nakshatra Index: {nakshatra_index}")

    today = datetime.now()

    if system in ['vimshottari', 'all']:
        print(f"\n{'='*120}")
        print(f"{'VIMSHOTTARI DASHA (120-Year Cycle)':^120}")
        print(f"{'='*120}\n")

        vimshottari_dashas = calculate_vimshottari_dasha(dt, moon_longitude, years)

        print(f"{'Mahadasha Lord':<20} {'Start Date':<20} {'End Date':<20} {'Duration (Years)':<20} {'Status':<20}")
        print("-" * 120)

        for dasha in vimshottari_dashas:
            start_str = dasha['start'].strftime('%d-%m-%Y')
            end_str = dasha['end'].strftime('%d-%m-%Y')
            years_str = f"{dasha['years']:.2f}"

            # Determine if this is current, past, or future
            if dasha['start'].date() <= today.date() <= dasha['end'].date():
                status = "🟢 CURRENT"
            elif dasha['end'].date() < today.date():
                status = "⚪ Past"
            else:
                status = "🔵 Future"

            print(f"{dasha['lord']:<20} {start_str:<20} {end_str:<20} {years_str:<20} {status:<20}")

            # Show subdivisions for current Mahadasha if requested
            if subdivision_level != 'mahadasha' and status == "🟢 CURRENT":
                # Calculate Antardashas
                print(f"\n  {'Antardasha within ' + dasha['lord'] + ' Mahadasha':^116}")
                print("  " + "-" * 116)
                print(f"  {'Antardasha Lord':<20} {'Start Date':<20} {'End Date':<20} {'Duration':<20} {'Status':<20}")
                print("  " + "-" * 116)

                antardashas = calculate_vimshottari_antardasha(dasha['lord'], dasha['start'], dasha['years'])
                for ad in antardashas:
                    ad_start_str = ad['start'].strftime('%d-%m-%Y')
                    ad_end_str = ad['end'].strftime('%d-%m-%Y')

                    # Format duration based on length
                    if ad['years'] >= 1:
                        ad_duration_str = f"{ad['years']:.2f} years"
                    else:
                        ad_duration_str = f"{ad['years']*12:.1f} months"

                    if ad['start'].date() <= today.date() <= ad['end'].date():
                        ad_status = "🟢 CURRENT"
                    elif ad['end'].date() < today.date():
                        ad_status = "⚪ Past"
                    else:
                        ad_status = "🔵 Future"

                    print(f"  {ad['lord']:<20} {ad_start_str:<20} {ad_end_str:<20} {ad_duration_str:<20} {ad_status:<20}")

                    # Show Pratyantardashas for current Antardasha if requested
                    if subdivision_level in ['pratyantardasha', 'sookshma', 'prana'] and ad_status == "🟢 CURRENT":
                        print(f"\n    {'Pratyantardasha within ' + ad['lord'] + ' Antardasha':^112}")
                        print("    " + "-" * 112)
                        print(f"    {'Pratyantar Lord':<20} {'Start Date':<20} {'End Date':<20} {'Duration':<20} {'Status':<20}")
                        print("    " + "-" * 112)

                        pratyantardashas = calculate_sub_periods(ad['lord'], ad['start'], ad['years'], "Pratyantardasha")
                        for pad in pratyantardashas:
                            pad_start_str = pad['start'].strftime('%d-%m-%Y')
                            pad_end_str = pad['end'].strftime('%d-%m-%Y')

                            if pad['years'] >= 1:
                                pad_duration_str = f"{pad['years']:.3f} years"
                            elif pad['years'] * 12 >= 1:
                                pad_duration_str = f"{pad['years']*12:.1f} months"
                            else:
                                pad_duration_str = f"{pad['years']*float(DAYS_PER_YEAR):.0f} days"

                            if pad['start'].date() <= today.date() <= pad['end'].date():
                                pad_status = "🟢 CURRENT"
                            elif pad['end'].date() < today.date():
                                pad_status = "⚪ Past"
                            else:
                                pad_status = "🔵 Future"

                            print(f"    {pad['lord']:<20} {pad_start_str:<20} {pad_end_str:<20} {pad_duration_str:<20} {pad_status:<20}")

                            # Show Sookshmas for current Pratyantardasha if requested
                            if subdivision_level in ['sookshma', 'prana'] and pad_status == "🟢 CURRENT":
                                print(f"\n      {'Sookshma within ' + pad['lord'] + ' Pratyantardasha':^108}")
                                print("      " + "-" * 108)
                                print(f"      {'Sookshma Lord':<20} {'Start Date':<20} {'End Date':<20} {'Duration':<20} {'Status':<20}")
                                print("      " + "-" * 108)

                                sookshmas = calculate_sub_periods(pad['lord'], pad['start'], pad['years'], "Sookshma")
                                for sook in sookshmas:
                                    sook_start_str = sook['start'].strftime('%d-%m-%Y')
                                    sook_end_str = sook['end'].strftime('%d-%m-%Y')
                                    sook_duration_str = f"{sook['years']*float(DAYS_PER_YEAR):.1f} days"

                                    if sook['start'].date() <= today.date() <= sook['end'].date():
                                        sook_status = "🟢 CURRENT"
                                    elif sook['end'].date() < today.date():
                                        sook_status = "⚪ Past"
                                    else:
                                        sook_status = "🔵 Future"

                                    print(f"      {sook['lord']:<20} {sook_start_str:<20} {sook_end_str:<20} {sook_duration_str:<20} {sook_status:<20}")

                                    # Show Pranas for current Sookshma if requested
                                    if subdivision_level == 'prana' and sook_status == "🟢 CURRENT":
                                        print(f"\n        {'Prana within ' + sook['lord'] + ' Sookshma':^104}")
                                        print("        " + "-" * 104)
                                        print(f"        {'Prana Lord':<20} {'Start Date':<20} {'End Date':<20} {'Duration':<20} {'Status':<20}")
                                        print("        " + "-" * 104)

                                        pranas = calculate_sub_periods(sook['lord'], sook['start'], sook['years'], "Prana")
                                        for prana in pranas:
                                            prana_start_str = prana['start'].strftime('%d-%m-%Y %H:%M')
                                            prana_end_str = prana['end'].strftime('%d-%m-%Y %H:%M')
                                            prana_duration_str = f"{prana['years']*float(DAYS_PER_YEAR)*24:.1f} hours"

                                            if prana['start'] <= datetime.now() <= prana['end']:
                                                prana_status = "🟢 CURRENT"
                                            elif prana['end'] < datetime.now():
                                                prana_status = "⚪ Past"
                                            else:
                                                prana_status = "🔵 Future"

                                            print(f"        {prana['lord']:<20} {prana_start_str:<20} {prana_end_str:<20} {prana_duration_str:<20} {prana_status:<20}")
                                        print()
                                print()
                        print()
                print()

    if system in ['yogini', 'all']:
        print(f"\n{'='*120}")
        print(f"{'YOGINI DASHA (36-Year Cycle)':^120}")
        print(f"{'='*120}\n")

        yogini_years = min(years, 36 * 3)  # Show up to 3 cycles
        yogini_dashas = calculate_yogini_dasha(dt, moon_longitude, yogini_years)

        print(f"{'Yogini Dasha':<20} {'Start Date':<20} {'End Date':<20} {'Duration (Years)':<20} {'Status':<20}")
        print("-" * 120)

        for dasha in yogini_dashas:
            start_str = dasha['start'].strftime('%d-%m-%Y')
            end_str = dasha['end'].strftime('%d-%m-%Y')
            years_str = f"{dasha['years']:.2f}"

            if dasha['start'].date() <= today.date() <= dasha['end'].date():
                status = "🟢 CURRENT"
            elif dasha['end'].date() < today.date():
                status = "⚪ Past"
            else:
                status = "🔵 Future"

            print(f"{dasha['lord']:<20} {start_str:<20} {end_str:<20} {years_str:<20} {status:<20}")

    print(f"\n{'='*120}\n")

def main():
    parser = argparse.ArgumentParser(
        description='Calculate Vedic Astrological Dashas',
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
    parser.add_argument('--system', type=str, default='all', choices=['vimshottari', 'yogini', 'all'],
                       help='Dasha system: vimshottari, yogini, or all (default: all)')
    parser.add_argument('--years', type=int, default=120,
                       help='Number of years to calculate (default: 120)')
    parser.add_argument('--level', type=str, default='mahadasha',
                       choices=['mahadasha', 'antardasha', 'pratyantardasha', 'sookshma', 'prana'],
                       help='Subdivision level: mahadasha, antardasha, pratyantardasha, sookshma, or prana (default: mahadasha)')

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

    # Display dashas
    display_dashas(dt, args.lat, args.lon, args.system, args.years, args.level)

if __name__ == "__main__":
    main()