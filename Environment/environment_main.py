import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import math
import warnings
import os
import matplotlib.cm as cm
import seaborn as sns
from matplotlib.ticker import ScalarFormatter
warnings.filterwarnings('ignore')

# define threshold here to examine if a country can further extract existing mines or new mines are needed
def threshold(save_path=None, figsize=(7.2, 6), show_plot=False):
    """
    Create box plots showing mine production distribution by mineral category.
    
    Parameters:
    -----------
    save_path : str, optional
        Path to save the figure. If None, figure won't be saved.
    figsize : tuple, optional
        Figure size as (width, height). Default is (7.2, 6).
    show_plot : bool, optional
        Whether to display the plot. Default is True.
    
    Returns:
    --------
    df : pandas.DataFrame
        The DataFrame containing the mine data showing threshold for further extraction or new mines.
    """
    
    # Data
    data = {
        "Mine Category": [
            "Lithium", "Nickel", "Lithium", "Copper", "Nickel",
            "Nickel", "Copper", "Copper", "Nickel", "Nickel",
            "Copper", "Copper", "Cobalt", "Lithium", "Lithium",
            "Lithium", "Copper", "Lithium", "Copper",
            "Copper", "Lithium", "Copper", "Nickel",
            "Nickel", "Lithium", "Lithium", "Nickel", "Nickel",
            "Copper", "Copper", "Copper", "Copper", "Copper",
            "Copper", "Copper", "Copper", "Copper", "Copper", "Copper",
            "Cobalt", "Cobalt", "Cobalt", "Cobalt", "Cobalt", "Cobalt"
        ],
        "Production (ton/year)": [
            5569, 13153, 15389, 50006, 1138,
            7569, 57652, 24907, 42106, 64951,
            75798, 53351, 1376, 5984, 4500,
            11571, 3685, 45679, 9393,
            159595, 14087, 133091, 16471,
            1140, 3093, 5453, 66, 7200,
            51210, 80491, 29776, 54003, 168923,
            171429, 55000, 25346, 103977, 77880, 10027,
            1444, 1130, 2267, 4117, 1376, 304,
        ]
    }

    # Create DataFrame
    df = pd.DataFrame(data)

    # Get unique minerals and create subplots
    minerals = df["Mine Category"].unique()
    n_minerals = len(minerals)

    # Create subplots 
    fig, axes = plt.subplots(1, 4, figsize=figsize)
    axes = axes.flatten()  # Flatten to make indexing easier

    # Create a box plot for each mineral
    for i, mineral in enumerate(minerals):
        mineral_data = df[df["Mine Category"] == mineral]
        medians_df = pd.DataFrame([
        {
        'Mineral': f"{mineral}",  # No need for f-string here since it's just the variable
        'Median_Production': df[df['Mine Category'] == mineral]['Production (ton/year)'].median()
        }
        for mineral in minerals
        ])

        # Create box plot on the specific subplot
        sns.boxplot(y=mineral_data["Production (ton/year)"], ax=axes[i], color=sns.color_palette()[i])

        # Customize each subplot
        axes[i].set_title(f"{mineral}", fontsize=10, fontweight='bold')
        axes[i].set_ylabel("Annual Production (ton/year)")
        axes[i].grid(axis='y', linestyle='--', alpha=0.7)

        # Add some statistics as text
        stats_text = f"Mean: {mineral_data['Production (ton/year)'].mean():.0f}\nMedian: {mineral_data['Production (ton/year)'].median():.0f}\nCount: {len(mineral_data)}"
        
        axes[i].text(0.02, -0.05, stats_text, transform=axes[i].transAxes,
                    verticalalignment='top', 
                    bbox=dict(boxstyle='round', edgecolor='none', facecolor='none', alpha=0.8), 
                    fontsize=8)

    # Hide any empty subplots
    if n_minerals < len(axes):
        for j in range(n_minerals, len(axes)):
            axes[j].set_visible(False)

    plt.tight_layout()
    
    # Save figure if path is provided
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
    
    # Show plot if requested
    if show_plot:
        plt.show()
    print(medians_df)
    return medians_df

# Carbon loss and environmental impact assessment
# Obtain production from underground mines and open-pit mines based on current proportion
def split_prod(production,country):
    cwd = os.getcwd()
    filename = cwd + str('/Environment/Underground percentage.csv')
    df = pd.read_csv(filename)
    if country in df['Country'].values:
        under_share = float(df[df['Country']==country]['Underground Share (%)'])
    else:
        under_share =  float(df[df['Country']=='Average']['Underground Share (%)'])
    mine_under = round(production * under_share/100)
    mine_open = round(production - mine_under)
    print(f'Of the total production from {country},{mine_under} tons come from underground mines and {mine_open} tons come from open-pit mines.')
    #print(mine_under)
    return [mine_under,mine_open]

# Obtain surface area from production of open-pit mines
# Takes open-pit mine ore production in million tons as input, outputs estimated open-pit mining area in km^2

def calculate_mining_area(production_Mt, 
                         rho_range=(1.4, 6.3),      # ore density (t/m³)
                         SRv_range=(2, 10.0),       # volume stripping ratio
                         alpha_range=(10, 45),      # pit slope angle (degrees)
                         d_range=(10, 300),         # pit depth (meters)
                         return_bounds=False):
    """
    Calculate pit surface area from ore production using pit geometry relationships.
    
    Parameters:
    -----------
    production_Mt : float
        Ore production in million tonnes
    rho_range : tuple
        Min and max ore density (tonnes/m³)
    SRv_range : tuple
        Min and max volume stripping ratio
    alpha_range : tuple
        Min and max pit slope angle (degrees)
    d_range : tuple
        Min and max pit depth (meters)
    return_bounds : bool
        If True, return (min, max, mean) areas. If False, return only mean.
    
    Returns:
    --------
    float or tuple
        Surface area in km² (mean only, or min/max/mean if return_bounds=True)
    """
    
    def _calculate_surface_area(Mp, rho, SRv, alpha_deg, d):
        """Calculate surface area for given parameters"""
        # Input validation
        if any(val <= 0 for val in [Mp, rho, d]) or SRv < 0 or not (0 < alpha_deg < 90):
            return np.nan
        
        # Convert production to tonnes
        Mp_tonnes = Mp * 1e6
        
        # Calculate pit volume equation
        RHS = (Mp_tonnes / rho) * (1 + SRv)
        
        # Calculate k = d × tan(α)
        k = d * np.tan(np.radians(alpha_deg))
        
        # Solve quadratic equation: πdR² - πdkR + (πdk²/3 - RHS) = 0
        a = np.pi * d
        b = -np.pi * d * k
        c = np.pi * d * k**2 / 3 - RHS
        
        # Calculate discriminant
        discriminant = b**2 - 4*a*c
        if discriminant < 0:
            return np.nan
        
        # Solve for surface radius R
        sqrt_disc = np.sqrt(discriminant)
        R1 = (-b + sqrt_disc) / (2*a)
        R2 = (-b - sqrt_disc) / (2*a)
        
        # Choose physically meaningful solution
        R = max(R1, R2) if R1 > 0 and R2 > 0 else (R1 if R1 > 0 else R2)
        
        # Check validity (bottom radius r > 0)
        r = R - k
        if r <= 0 or R <= 0:
            return np.nan
        
        # Return surface area in km²
        # Assume area within 6km range of the mining pit will be impacted [lit value]
        return (np.pi * (R+6000)**2) / 1e6
    
    # Sample parameter space
    n_samples = 20  
    areas = []
    
    # Generate parameter combinations
    rho_vals = np.linspace(rho_range[0], rho_range[1], n_samples)
    SRv_vals = np.linspace(SRv_range[0], SRv_range[1], n_samples)
    alpha_vals = np.linspace(alpha_range[0], alpha_range[1], n_samples)
    d_vals = np.linspace(d_range[0], d_range[1], n_samples)
    
    # Calculate area for all parameter combinations
    for rho in rho_vals:
        for SRv in SRv_vals:
            for alpha in alpha_vals:
                for d in d_vals:
                    area = _calculate_surface_area(production_Mt, rho, SRv, alpha, d)
                    if not np.isnan(area):
                        areas.append(area)
    
    if not areas:
        return np.nan if not return_bounds else (np.nan, np.nan, np.nan)
    
    areas = np.array(areas)
    
    if return_bounds:
        print(f"Estimated mining area for {production_Mt} Mt ore production: min={np.min(areas):.2f} km², max={np.max(areas):.2f} km², mean={np.mean(areas):.2f} km²")
        return np.min(areas), np.max(areas), np.mean(areas)
    else:
        #area = (np.min(areas)+np.max(areas))/2
        area = np.max(areas)
        print(f"Estimated mining area for {production_Mt} Mt ore production: {area:.2f} km²")
        return area
    

# Calculate carbon loss based on open-pit mine area
def open_impact(country,area):
    # area in unit of square kilometer
    cwd = os.getcwd()
    filename = cwd + str('/Environment/Country list.csv')
    df = pd.read_csv(filename)
    if country in df['Country'].values:
        average_c = float(df[df['Country']==country]['combined weighted CO2 released [gCO2/km^2]'])
    carbon_loss = area * average_c
    print(f'Carbon loss in grams of CO2 resulted from open pit mining: {carbon_loss:.2e}')
    return carbon_loss

# Evaluate environmental impact from extractive activities for underground mines
# quantity is measured in tons
# for nickel
def nickel_mining_burden(quantity,country):
    cwd = os.getcwd()
    filename1 = cwd + str('/Environment/GREET Data.xlsx')
    df1 = pd.read_excel(filename1, sheet_name='Nickel')
    # set sulfidic ore and laterite ore share  
    sulf_ore = 0.8
    lat_ore = 1 - sulf_ore
    # calculate total energy, water consumption, and GHG emissions for all nickel produced
    nickel_total_energy = df1[str(country)+' sulfidic ore mining'].values[1]*quantity*sulf_ore + df1[str(country)+' laterite ore mining'].values[1]*quantity*lat_ore
    nickel_total_energy = round(nickel_total_energy,-5)
    nickel_water = df1[str(country)+' sulfidic ore mining'].values[6]*quantity*sulf_ore + df1[str(country)+' laterite ore mining'].values[6]*quantity*lat_ore
    nickel_water = round(nickel_water,-5)
    nickel_GHG = df1[str(country)+' sulfidic ore mining'].values[20]*quantity*sulf_ore + df1[str(country)+' laterite ore mining'].values[20]*quantity*lat_ore
    nickel_GHG = round(nickel_GHG,-5)
    print(f'Total Energy in mmBtu: {nickel_total_energy:.2e}')
    print(f'Water in Gallons: {nickel_water:.2e}')
    print(f'GHG in grams CO2 from nickel mining: {nickel_GHG:.2e}')
    print(f'GHG in grams per ton of nickel mining in {country}: {nickel_GHG/quantity:.2e}')
    return nickel_GHG

# for cobalt
def cobalt_mining_burden(quantity,country):
    cwd = os.getcwd()
    filename1 = cwd + str('/Environment/GREET Data.xlsx')
    df1 = pd.read_excel(filename1, sheet_name='Cobalt')
    cobalt_total_energy = df1['Cobalt Ore Mining'].values[1]*quantity
    cobalt_total_energy = round(cobalt_total_energy,-5)
    cobalt_water = df1['Cobalt Ore Mining'].values[6]*quantity
    cobalt_water = round(cobalt_water,-5)
    cobalt_GHG = df1['Cobalt Ore Mining'].values[20]*quantity
    cobalt_GHG = round(cobalt_GHG,-5)
    print(f'Total Energy in mmBtu: {cobalt_total_energy:.2e}')
    print(f'Water in Gallons: {cobalt_water:.2e}')
    print(f'GHG in grams from cobalt mining: {cobalt_GHG:.2e}')
    print(f'GHG in grams from mining per ton of cobalt in {country}: {cobalt_GHG/quantity:.2e}')
    return cobalt_GHG

# for copper
def copper_mining_burden(quantity,country):
    cwd = os.getcwd()
    filename1 = cwd + str('/Environment/GREET Data.xlsx')
    df1 = pd.read_excel(filename1, sheet_name='Copper')
    if country == 'Chile':
        copper_total_energy = df1['Chile'].values[1]*quantity
        copper_water = df1['Chile'].values[6]*quantity
        copper_GHG = df1['Chile'].values[20]*quantity
    elif country == 'United States' or 'North America':
        copper_total_energy = df1['US'].values[1]*quantity
        copper_water = df1['US'].values[6]*quantity
        copper_GHG = df1['US'].values[20]*quantity
    else:
        copper_total_energy = df1['Avg Copper Mining'].values[1]*quantity
        copper_water = df1['Avg Copper Mining'].values[6]*quantity
        copper_GHG = df1['Avg Copper Mining'].values[20]*quantity
    copper_total_energy = round(copper_total_energy,-5)
    copper_water = round(copper_water,-5)
    copper_GHG = round(copper_GHG,-5)
    print(f'Total Energy in mmBtu: {copper_total_energy:.2e}')
    print(f'Water in Gallons: {copper_water:.2e}')
    print(f'GHG in grams from copper mining: {copper_GHG:.2e}')
    print(f'GHG in grams from mining per ton of copper in {country}: {copper_GHG/quantity:.2e}')
    return copper_GHG

# for lithium
def lithium_mining_burden(quantity,country,sensitivity):
    cwd = os.getcwd()
    filename1 = cwd + str('/Environment/GREET Data.xlsx')
    df1 = pd.read_excel(filename1, sheet_name='Lithium')
    # assume Chile uses brine for lithium production and all other countries use spodumene concentrate
    if country != 'Chile' or (country == 'Chile' and sensitivity):
        # from GREET1 Li_Chemicals tab, production of 1 ton Li2CO3 requires 7.3 ton Spodumene concentrate 
        # lithium is 18.7 percent mass of Li2CO3
        spodumene = quantity/0.187*7.3
        lithium_total_energy = df1['Spodumene Concentrate from Ore Mining'].values[1]*spodumene
        lithium_total_energy = round(lithium_total_energy,-5)
        lithium_water = df1['Spodumene Concentrate from Ore Mining'].values[6]*spodumene
        lithium_water = round(lithium_water,-5)
        lithium_GHG = df1['Spodumene Concentrate from Ore Mining'].values[20]*spodumene
        lithium_GHG = round(lithium_GHG,-5)
        print(f'GHG in grams per ton of spodumene concentrate in {country}: {lithium_GHG/spodumene:.4e}')
        print(f'GHG in grams per ton from mining of lithium in {country}: {lithium_GHG/quantity:.4e}')
    else:
        # from GREET1 Li_Chemicals tab, production of 1 ton Li2CO3 in Chile requires 4 ton concentrated lithium brine
        brine = quantity*4
        lithium_total_energy = df1.iloc[:,2].values[1]*brine
        lithium_total_energy = round(lithium_total_energy,-5)
        lithium_water = df1.iloc[:,2].values[6]*brine
        lithium_water = round(lithium_water,-5)
        lithium_GHG = df1.iloc[:,2].values[20]*brine
        lithium_GHG = round(lithium_GHG,-5)
        print(f'GHG in grams per ton of concentrated brine in Chile: {lithium_GHG/brine:.2e}')
        print(f'GHG in grams per ton from mining of lithium in Chile: {lithium_GHG/quantity:.2e}')
    print(f'Total Energy in mmBtu: {lithium_total_energy:.2e}')
    print(f'Water in Gallons: {lithium_water:.2e}')
    print(f'GHG in grams from lithium mining: {lithium_GHG:.4e}')
    return lithium_GHG

if __name__ == '__main__':
    threshold()