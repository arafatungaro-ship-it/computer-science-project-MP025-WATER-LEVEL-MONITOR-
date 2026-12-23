import csv
import math
import matplotlib.pyplot as plt

percentage_for_refilling = 20

input_file = "tank_readings.csv"
output_file = "tank_report.csv"

def refill_point_calculation():

    tank_volume = []

    with open("tank_readings.csv", "r") as file:
        csv_reader = csv.DictReader(file)
        for row in csv_reader:
            h = float(row["tank_height"])
            r = float(row["radius_cm"])
            refill_amount = (math.pi * r**2 * h / 1000) * 0.01
            tank_volume.append(refill_amount)

        return tank_volume

def calculate_level(distance_cm, tank_height_cm):
    """calculates the water depth."""
    if distance_cm <= 0:
        raise ValueError("Distance cannot be less than zero.")
    if tank_height_cm <= 0:
        raise ValueError("tank_height_cm cannot be zero.")
    if distance_cm > tank_height_cm:
        raise ValueError("Distance cannot be greater than the tank height.")

    return tank_height_cm - distance_cm


def calculate_volume_litres(radius_cm, water_depth_cm):
    """calculate the water volume in the tank in litres."""
    radius_metres = radius_cm / 100
    if radius_cm <= 0:
        raise ValueError("ERROR. Please input a valid radius measurement.")
    depth_metres = water_depth_cm / 100
    volume_cubic_metres = math.pi * radius_metres ** 2 * depth_metres
    return volume_cubic_metres * 1000


def calculate_percentage_full(water_depth_cm, tank_height_cm):
    """calculates how full the tank is in percentage"""
    return water_depth_cm / tank_height_cm * 100


def calculate_days_remaining(current_volume, average_daily_use):
    """calculates how many days of water is remaining in the tank"""
    if average_daily_use <= 0:
        return float("inf")
    return current_volume / average_daily_use


def read_sensor_data(filename):
    """reads the readings and tank measurements from the CSV."""
    readings = []

    with open(filename, "r") as file:
        csv_reader = csv.DictReader(file)

        interval_minutes = 15

        for row_index, row in enumerate(csv_reader):
            reading = {"minutes_past": row_index * interval_minutes,
                "distance": float(row["distance_to_surface_readings_(cm)_every_15_minutes"]),
                "tank_height": float(row["tank_height"]),
                "tank_radius": float(row["radius_cm"]),}

            readings.append(reading)

    if  readings == 0:
        raise ValueError("CSV file has no sensor readings. Please ensure you have input the values")

    return readings


def process_readings(readings):
    """calculate the water level, volume, and fullness for every reading."""
    processed_readings = []

    for reading in readings:
        tank_height = reading["tank_height"]
        water_level = calculate_level(reading["distance"], tank_height)
        volume = calculate_volume_litres(reading["tank_radius"], water_level)
        fullness = calculate_percentage_full(water_level, tank_height)

        processed_readings.append({"minutes_past": reading["minutes_past"],
            "distance": reading["distance"],
            "tank_height": tank_height,
            "tank_radius": reading["tank_radius"],
            "level_cm": round(water_level, 2),
            "volume_l": round(volume, 2),
            "percent_full": round(fullness, 2),})

    return processed_readings

def calculate_daily_average_use(readings):
    """calculates the average amount of water consumed daily"""
    total_used = 0

    for index in range(1, len(readings)):
        previous_volume = readings[index - 1]["volume_l"]
        current_volume = readings[index]["volume_l"]
        water_used = previous_volume - current_volume

        if water_used > 0:
            total_used += water_used

    minutes_past = (readings[-1]["minutes_past"] - readings[0]["minutes_past"])


    days_past = minutes_past / 1440
    if days_past == 0:
        days_past = 1

    return total_used / days_past


def detect_refills(readings, refill_thresholds):
    """find readings where the tank volume increased enough to count as a refill"""
    refill_positions = []

    for index in range(1, len(readings)):
        previous_volume = readings[index - 1]["volume_l"]
        current_volume = readings[index]["volume_l"]
        volume_increase = current_volume - previous_volume

        if volume_increase > refill_thresholds[index]:
            refill_positions.append(index)

    return refill_positions


def generate_alerts(readings, average_daily_use):
    alerts = []
    latest_reading = readings[-1]

    if latest_reading["percent_full"] < percentage_for_refilling:
        days_left = calculate_days_remaining(latest_reading["volume_l"], average_daily_use)
        alert = (f"REFILL ALERT: {latest_reading['percent_full']:.1f}% full," 
                 f"{days_left:.2f} days remaining.")

        alerts.append(alert)

    return alerts


def save_report(readings, filename):
    """saves the results in the report CSV"""
    column_names = ["minutes_past", "distance_cm", "tank_height_cm","tank_radius_cm", "level_cm", "volume_l", "percent_full",]

    with open(filename, "w", newline="") as file:
        csv_writer = csv.DictWriter(file, column_names)
        csv_writer.writeheader()

        for reading in readings:
            report_row = {
                "minutes_past": reading["minutes_past"],
                "distance_cm": reading["distance"],
                "tank_height_cm": reading["tank_height"],
                "tank_radius_cm": reading["tank_radius"],
                "level_cm": reading["level_cm"],
                "volume_l": reading["volume_l"],
                "percent_full": reading["percent_full"],
            }
            csv_writer.writerow(report_row)


def plot_volume(readings, refill_positions):
    """plots the graph of volume against time"""
    times = [reading["minutes_past"] for reading in readings]
    volumes = [reading["volume_l"] for reading in readings]

    plt.figure(figsize=(12, 6))
    plt.plot(times, volumes)

    for position in refill_positions:
        plt.scatter(
            times[position], volumes[position], color="red", s=80,label="Refill event",)

    plt.title( "volume against time")
    plt.xlabel("time (minutes)")
    plt.ylabel("Volume (L)")
    plt.grid(True)
    plt.tight_layout()
    plt.show()


def main():
    readings = read_sensor_data(input_file)
    processed_readings = process_readings(readings)
    average_daily_use = calculate_daily_average_use(processed_readings)
    refill_thresholds = refill_point_calculation()
    refill_positions = detect_refills(processed_readings, refill_thresholds)
    alerts = generate_alerts(processed_readings, average_daily_use)

    save_report(processed_readings, output_file)
    plot_volume(processed_readings, refill_positions)

    latest_reading = processed_readings[-1]
    print(f"Your updated volume is {latest_reading['volume_l']} litres")

    if average_daily_use > 0:
        days_left = calculate_days_remaining(
            latest_reading["volume_l"], average_daily_use
        )
        print(f"Days remaining: {days_left:.2f}")

    print("\nAlerts:")
    if alerts:
        for alert in alerts:
            print(alert)
    else:
        print("None")

if __name__ == "__main__":
    main()
