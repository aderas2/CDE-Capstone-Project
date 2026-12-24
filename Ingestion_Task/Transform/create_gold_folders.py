"""
Create the expected Gold layer folder structure before Gold transformations.
Run from the project root or through the Airflow DAG.
"""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
GOLD_ROOT = PROJECT_ROOT / "Data_Lake" / "Gold"

GOLD_FOLDERS = [
    GOLD_ROOT / "Superbase",
    GOLD_ROOT / "S3" / "App_Events",
    GOLD_ROOT / "S3" / "Driver_GPS_Pings",
    GOLD_ROOT / "Google_Drive" / "Courier_Shifts_Incentives",
    GOLD_ROOT / "Google_Drive" / "Marketing_Campaigns_Promos",
    GOLD_ROOT / "Google_Drive" / "Restaurant_Commission_Contracts",
    GOLD_ROOT / "Google_Drive" / "Support_Refunds_Disputes",
    GOLD_ROOT / "Integrated_Analytics",
]

def main():
    print("PREPARING GOLD LAYER FOLDERS")
    print("=" * 55)

    for folder in GOLD_FOLDERS:
        folder.mkdir(parents=True, exist_ok=True)
        print(f"Ready: {folder.relative_to(PROJECT_ROOT)}")

    print(f"\\nGold folder preparation completed: {len(GOLD_FOLDERS)} folders.")

if __name__ == "__main__":
    main()
