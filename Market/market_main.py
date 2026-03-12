import statsmodels.api as sm
from statsmodels.tsa.stattools import adfuller
import numpy as np
import pandas as pd
import os

def estimate_supply_elasticity(series1, series2, alpha=0.05):
    """
    Estimates price elasticity of supply using logs and differencing if needed for stationarity,
    matching years between price and supply Series with different ranges.
    
    Args:
        series1 (pd.Series): Price data with year index
        series2 (pd.Series): Supply (quantity) data with year index
        alpha (float): Significance level for stationarity tests
    
    Returns:
        elasticity coefficient
    """
    
    # Ensure inputs are Pandas Series
    if not isinstance(series1, pd.Series) or not isinstance(series2, pd.Series):
        raise ValueError("Both series1 and series2 must be Pandas Series")
    
    # Find common years between the two Series' indices
    common_years = series1.index.intersection(series2.index)
    
    # Check if there are any overlapping years
    if len(common_years) == 0:
        raise ValueError("No overlapping years between price and supply Series")
    
    # Filter both Series to include only common years
    price_aligned = series1.loc[common_years]
    supply_aligned = series2.loc[common_years]
    
    # Combine into a DataFrame
    df = pd.DataFrame({
        'price': price_aligned,
        'qty': supply_aligned
    }).dropna()  # Drop any remaining NaN values
    
    # Check if there’s enough data after alignment
    if len(df) < 2:
        raise ValueError("Insufficient data after aligning indices")
    
    # Define column names for transformations
    cols = {
        'log_q': 'ln_qty',
        'log_p': 'ln_price',
        'diff_log_q': 'diff_ln_qty',
        'diff_log_p': 'diff_ln_price'
    }
    
    # Log transformation (ensure no zero/negative values)
    if (df['qty'] <= 0).any() or (df['price'] <= 0).any():
        raise ValueError("Price and quantity must be positive for log transformation")
    df[cols['log_q']] = np.log(df['qty'])
    df[cols['log_p']] = np.log(df['price'])
    
    # Check stationarity of logged series
    q_stationary = adfuller(df[cols['log_q']])[1] < alpha
    p_stationary = adfuller(df[cols['log_p']])[1] < alpha
    
    # Determine if differencing is needed
    needs_differencing = not (q_stationary and p_stationary)
    
    if needs_differencing:
        # Apply differencing
        df[cols['diff_log_q']] = df[cols['log_q']].diff()
        df[cols['diff_log_p']] = df[cols['log_p']].diff()
        df = df.dropna()  # Remove NaN from differencing
        
        # Prepare variables for regression
        y = df[cols['diff_log_q']]
        X = sm.add_constant(df[cols['diff_log_p']])
        method = "log-differenced"
    else:
        # Use log levels directly
        y = df[cols['log_q']]
        X = sm.add_constant(df[cols['log_p']])
        method = "log-levels"
    
    # Check if there’s enough data for regression
    if len(y) < 2:
        raise ValueError("Insufficient data points for regression after processing")
    
    # Run regression
    model = sm.OLS(y, X).fit()
    
    # Get elasticity (coefficient is elasticity in both methods)
    elasticity_col = cols['diff_log_p'] if needs_differencing else cols['log_p']
    elasticity = model.params[elasticity_col]
    
    return elasticity

def mineral_price(mineral):
    # Get current working directory and file path
    cwd = os.getcwd()
    filename1 = cwd + '/Market/mineral_price.csv'
    
    # Read CSV file and take relevant data from column 270 onward
    df1 = pd.read_csv(filename1, index_col=0).iloc[:, 270:]

    # Convert column headers to datetime format (assumes MM-YY format)
    df1.columns = pd.to_datetime(df1.columns, format='%y-%b')

    # Mapping minerals to their corresponding row indices
    mineral_rows = {'nickel': 4, 'copper': 2, 'cobalt': 1, 'lithium': 3}
    
    if mineral not in mineral_rows:
        raise ValueError(f"Mineral '{mineral}' not found in dataset! Available: {list(mineral_rows.keys())}")

    # Extract the corresponding row and transpose to make the columns a row
    price_dt1 = pd.DataFrame(df1.iloc[mineral_rows[mineral], :]).T  

    # Set the datetime column headers as index
    price_dt1 = price_dt1.T
    price_dt1.index = df1.columns  # Ensuring DateTimeIndex

    # Resample by year 
    df_yearly = price_dt1.resample('YE').sum()

    # Convert datetime index to just the year
    # df_yearly_avg.index = df_yearly_avg.index.year
    
    return pd.Series(np.array(df_yearly).flatten())

def supply_data(file_path, sheet_name=None):
    """
    Plot current supply data for specified mineral from Excel file.
    
    Parameters:
    file_path (str): Path to Excel file containing supply data
    sheet_name (str): Sheet name ('nickel', 'lithium', 'cobalt', 'copper')
    
    Returns:
    tuple: (current_data_array, world_supply_series)
    """
    
    # Load and process data
    data = pd.read_excel(file_path, sheet_name=sheet_name, index_col=0).T
    data.index = pd.to_datetime(data.index.astype(str)).strftime('%Y')
    
    # Define countries based on mineral type
    country_mapping = {
        'nickel': ['Indonesia', 'Russia', 'Philippines'],
        'lithium': ['Australia', 'Chile', 'China'],
        'cobalt': ['Australia', 'Congo', 'Russia'],
        'copper': ['United States', 'Chile', 'Peru', 'China']
    }
    
    if sheet_name not in country_mapping:
        raise ValueError(f"Unsupported sheet name. Use: {list(country_mapping.keys())}")
    
    selected_columns = data[country_mapping[sheet_name]]
    world_supply = data['World total']
    
    return np.array(selected_columns), world_supply


def future_supply_allocation_function(future_total_supply, mineral_type, removed_country, other_country_portion=False,
                                      scenario='production ratio'):
    # Mineral data included within the function
    mineral_data = {
        'nickel': {
            'world_production': 3600000,
            'country_production': {'Indonesia': 1800000, 'Russia': 200000, 'Philippines': 400000}, 
            'area': {'Indonesia': 1904569, 'Russia': 17098242, 'Philippines': 300000},
            'reserve': {'Indonesia': 55000000, 'Russia': 8300000, 'Philippines': 4800000}
        },
        'cobalt': {
            'world_production': 230000,
            'country_production': {'Australia': 4600, 'Russia': 8800, 'DRC': 170000},
            'area': {'Australia': 7741220, 'Russia': 17098242, 'DRC': 342000},
            'reserve': {'Australia': 1700000, 'Russia': 250000, 'DRC': 6000000}
        },
        'copper': {
            'world_production': 22000000,
            'country_production': {'United States': 1100000, 'Chile': 5000000, 'Peru': 2600000, 'China':1700000},
            'area': {'United States': 9833517, 'Chile': 756102, 'Peru': 1285216, 'China': 9596960},
            'reserve': {'United States': 50000000, 'Chile': 190000000, 'Peru': 120000000, 'China': 41000000}
        },
        'lithium': {
            'world_production': 180000,
            'country_production': {'Australia': 86000, 'Chile': 44000, 'China': 33000},
            'area': {'Australia': 7741220, 'Chile': 756102, 'China': 9596960},
            'reserve': {'Australia': 6200000, 'Chile': 9300000, 'China': 3000000}
        }
    }

    if mineral_type not in mineral_data:
        raise ValueError(f"Invalid mineral type. Choose from {list(mineral_data.keys())}")

    mineral = mineral_data[mineral_type]

    if other_country_portion:
        # Adjust total supply by the portion produced by the relevant countries
        total_country_production = sum(mineral['country_production'].values())
        future_total_supply = future_total_supply * total_country_production / mineral['world_production']

    if scenario == 'production ratio':
        supply_data = mineral['country_production']
        filtered_supply_data = {country: supply for country, supply in supply_data.items() if country not in removed_country}
        total_supply_ratio = sum(filtered_supply_data.values())
        return [ (country, future_total_supply * filtered_supply_data[country] / total_supply_ratio) for country in filtered_supply_data]

    elif scenario == 'country area ratio':
        area_data = mineral['area']
        filtered_area_data = {country: area for country, area in area_data.items() if country not in removed_country}
        total_area_ratio = sum(filtered_area_data.values())
        return [(country, future_total_supply * filtered_area_data[country] / total_area_ratio) for country in filtered_area_data]

    elif scenario == 'country reserve ratio':
        reserve_data = mineral['reserve']
        filtered_reserve_data = {country: reserve for country, reserve in reserve_data.items() if country not in removed_country}
        total_reserve_ratio = sum(filtered_reserve_data.values())
        return [(country, future_total_supply * filtered_reserve_data[country] / total_reserve_ratio) for country in filtered_reserve_data]    

    else:
        raise ValueError("Invalid scenario. Choose from 'supply ratio', 'country area ratio', or 'country reserve ratio'.")

# Example function calls
# if __name__ == '__main__':
#     result = future_supply_allocation_function(4000000, 'nickel', scenario='country reserve ratio')
#     print(result)