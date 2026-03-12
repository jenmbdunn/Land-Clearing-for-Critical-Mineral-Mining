# -*- coding: utf-8 -*-
"""
EJAtlas mineral extraction counter

What this script does
---------------------
1) Reads the Excel file "EJAtlas_dataset.xlsx"
   from the SAME folder as this .py file.
2) Cleans date fields, extracts Start.Year / End.Year (YYYY).
3) Keeps only "Mineral Ores and Building Materials Extraction" cases.
4) Applies a manual correction map for Start.Year based on Conflict.Id
5) Outputs counts PER COUNTRY for:
   - total occurrences in the selected first-level category
   - occurrences with Start.Year >= 1990 OR End.Year >= 1990
6) Saves the result as "Filtered.xlsx" in the SAME folder as this .py.

Usage
-----
python EJatlas mineral extraction counter.py

Notes
-----
- Requires pandas and openpyxl installed.
- Excel sheet name: "EJAtlas Data", header row index = 1 (2nd row).
"""

from pathlib import Path
import sys
import pandas as pd

SEPARATOR = "=" * 80

def print_section(title: str) -> None:
    """Print a clear section header for readability."""
    print("\n" + SEPARATOR)
    print(title)
    print(SEPARATOR)

def main():

    # 1) Resolve paths (Excel in the same folder as this script)

    script_dir = Path(__file__).resolve().parent
    excel_name = "EJAtlas_dataset.xlsx"
    excel_path = script_dir / excel_name
    output_path = script_dir / "Conflicts_number.xlsx"

    print_section("1) File locations")
    print(f"Script directory: {script_dir}")
    print(f"Input Excel     : {excel_path}")
    print(f"Output Excel    : {output_path}")

    # 2) Load data
    print_section("2&3) Data loading and cleaning")
    df = pd.read_excel(excel_path, sheet_name="EJAtlas Data", header=1)

    # 3) Date cleaning & deriving Start.Year / End.Year (YYYY)
    
    # Normalize "Start.Date" and "End.Date"
    df[["Start.Date", "End.Date"]] = df[["Start.Date", "End.Date"]].replace(
        ["NULL", "0", "", " "], pd.NA
    )

    year_pattern = r"\b(\d{4})\b"

    df["Start.Year"] = (
        df["Start.Date"]
        .astype(str)
        .str.extract(year_pattern, expand=False)
        .astype("Int64")
    )
    df["End.Year"] = (
        df["End.Date"]
        .astype(str)
        .str.extract(year_pattern, expand=False)
        .astype("Int64")
    )

    # 4) Keep only mineral extraction cases

    print_section("4) Filtering to mineral extraction cases")
    category = "Mineral Ores and Building Materials Extraction"
    mineral_df = df[df["First.level.category"] == category][
        ["Conflict.Id", "Country", "First.level.category", "Start.Year", "End.Year"]
    ].copy()

    print(f"Number of mineral extraction cases: {len(mineral_df)}")
    print(f"Unique countries in these cases   : {mineral_df['Country'].nunique()}")


    # 5) Manual Start.Year correction by Conflict.Id (solely for interested countries)
    missing_start_before = int(mineral_df["Start.Year"].isna().sum())
    print(f"Missing Start.Year before manual fix: {missing_start_before}")

    print_section("5) Manual Start.Year correction")
    mask_na = mineral_df["Start.Year"].isna()
    conflict_ids_na_list = (
        mineral_df.loc[mask_na, "Conflict.Id"].dropna().unique().tolist()
    )
    print("Conflict.Id with Start.Year = <NA> (before fix):")
    print(conflict_ids_na_list)

    # Manually fill the data gap
    year_map = {
        209: 2006, 722: 1994, 840: 1997, 843: 1995, 1481: 1993, 1999: 2011, 2099: 2005,
        2222: 2016, 2304: 2010, 2770: 2010, 2909: 2000, 3369: 2000, 4160: 2014,
        5614: 2000, 6186: 2008, 6403: 2008, 935: 2010, 940: 2002, 949: 2010,
        951: 2010, 2518: 2013
    }
    mineral_df["Start.Year"] = mineral_df["Start.Year"].fillna(
        mineral_df["Conflict.Id"].map(year_map)
    ).astype("Int64")

    remaining_na = int(mineral_df["Start.Year"].isna().sum())
    countries=["Peru","Brazil","India","Philippines","Chile","Indonesia","South Africa","China","United States of America ","Canada","Russian Federation","Venezuela","Congo, Dem. Rep.","Australia","Suriname"]
    remaining_na_interested = int(mineral_df[mineral_df["Country"].isin(countries)]["Start.Year"].isna().sum())
    print(f"Missing Start.Year after manual fix : {remaining_na}")
    print(f"Missing Start.Year after manual fix for interested countries: {remaining_na_interested}")


    # 6) Country counts

    print_section("6) Building per-country counts")
    # All countries appearing in the mineral_df
    all_countries = sorted(mineral_df["Country"].dropna().unique().tolist())
    print(f"Total unique countries considered: {len(all_countries)}")

    # Total counts per country
    s_all = mineral_df["Country"].value_counts()

    # Counts since 1990 based on (Start.Year>=1990) OR (End.Year>=1990)
    year_df = mineral_df[
        (mineral_df["Start.Year"] >= 1990) | (mineral_df["End.Year"] >= 1990)
    ]
    s_1990 = year_df["Country"].value_counts()

    # Combine and reindex so that countries with zero counts are kept
    df_counts = pd.DataFrame({
        "total_number": s_all,
        "number_after_1990": s_1990
    }).reindex(all_countries).fillna(0).astype(int)

    # Country names normalization
    country_map={
        "United States of America ":"United States",
        "Russian Federation":"Russia",
        "Congo, Dem. Rep.":"DRC"
        }
    df_counts.index = df_counts.index.to_series().replace(country_map).values
    
    print("Preview of resulting per-country number of conflicts (top 10 rows):")
    print(df_counts.to_string())


    # 7) Save output

    print_section("7) Saving output")
    df_counts.to_excel(output_path)
    print(f"Saved per-country counts to: {output_path}")

    print_section("Done")

if __name__ == "__main__":
    main()
