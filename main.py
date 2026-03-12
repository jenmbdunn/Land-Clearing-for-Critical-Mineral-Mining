# imports
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os
import math
from Social.social_main import s_cons
from Policy.policy_main import p_cons
from Market.market_main import *
from Environment.environment_main import *

# ask the user for input mineral and demand increase
# input year is set to 2040
def set_input():
    print('Which mineral are you looking at?')
    input_mineral = input('cobalt\ncopper\nlithium\nnickel: ')
    assert type(input_mineral) == str, f"Please input the correct mineral for North America"
    assert input_mineral=='cobalt' or input_mineral=='copper' or input_mineral=='lithium' or input_mineral=='nickel'
    input_year = 2040 
    print('This model will evaluate the environmental impacts of mining the selected critical mineral for the year of 2040')
    input_demand = input('Please enter the global demand of the selected mineral in tons for 2040: ')
    try:
        input_demand = float(input_demand)
    except:
        print("Please input a number for the demand")
    if input_mineral == 'nickel':
        countries = ['Indonesia','Russia','Philippines']
    elif input_mineral == 'cobalt':
        countries = ['Australia','DRC','Russia']
    elif input_mineral == 'lithium':
        countries = ['Australia','Chile','China']
    else:
        countries = ['United States','Chile','Peru','China']
    return (input_mineral,input_year,input_demand,countries)

# function to normalize market, social, and policy adjustment for elascity from 0 to 1
def normalize_constraints(constraints):

    min_val = min(constraints)
    max_val = max(constraints)
    
    if max_val == min_val:
        normalized_constraints = [0.5 if x != 0 else 0 for x in constraints]  # Neutral value or 0
    else:
        normalized_constraints = [0.01 + 0.98 * (x - min_val) / (max_val - min_val) for x in constraints]
    
    return normalized_constraints


# calculates normalized market elasticity here
def market(mineral,statement=True): 
    # convert mineral price data to annual average
    price = mineral_price(mineral)

    # supply prediction
    cwd = os.getcwd()
    sup = supply_data(cwd+'/Market/mineral supply.xlsx', sheet_name=mineral)[0]

    country_elas = []
    for i in range(sup.shape[1]):
        country_sup = pd.Series(sup[:,i])
        # elasticity calculation for leading supplying countries
        country_elas.append(estimate_supply_elasticity(price,country_sup))

    if mineral == 'nickel':
        countries = ['Indonesia','Russia','Philippines']
    elif mineral == 'lithium':
        countries = ['Australia','Chile','China']
    elif mineral == 'cobalt':
        countries = ['Australia','DRC','Russia']
    elif mineral == 'copper':
        countries = ['United States','Chile','Peru','China']

    country_elas = np.absolute(country_elas)
    for i, country in enumerate(countries):
        if statement:
            print(f'Supply side price elasticity of {country} is {country_elas[i]:.3e}')
    imax = np.argmax(country_elas)
    largest_country = countries[imax]
    if statement:
        print(f'{largest_country} has the largest price elasticity')
    # Normalize the constraints to 0–1
    # Return as a Pandas Series with country index
    return (normalize_constraints(country_elas))
    
# calculates normalized social adjustment index here
def social(countries,table=True):
    df = s_cons()
    social_constraints = []
    filtered_df = df[df['Country Name'].isin(countries)]
    order_dict = {country: idx for idx, country in enumerate(countries)}
    filtered_df = filtered_df.assign(order=filtered_df['Country Name'].map(order_dict)).sort_values('order').drop('order', axis=1)
    if table:
        print(filtered_df)
    for country in countries:
            country_data = filtered_df[filtered_df['Country Name'] == country]
            constraints = country_data['Social Adjustment'].astype(float).mean()
            social_constraints.append(constraints)
    return pd.Series(normalize_constraints(social_constraints), index=countries)

# calculates normalized policy adjustment index here, taking data from 2024 Fraser Institute Report
# Regional average is taken for US, Australia, and Argentina
# PPI for China is unavailable for 2024, taking 2022 instead
def policy(countries,table=True):
    df = p_cons().round(2)
    policy_constraints = []
    filtered_df = df[df['Country'].isin(countries)]
    order_dict = {country: idx for idx, country in enumerate(countries)}
    filtered_df = filtered_df.assign(order=filtered_df['Country'].map(order_dict)).sort_values('order').drop('order', axis=1)
    if table:
        print(filtered_df)
    for country in countries:
        country_data = filtered_df[filtered_df['Country'] == country]
        constraints = country_data['Policy Constraint'].astype(float).mean()
        policy_constraints.append(constraints)
    
    #print(pd.Series(normalized_constraints, index=countries))
    return pd.Series(normalize_constraints(policy_constraints), index=countries)

# calculates adjusted elasticity and remove countries with extremely small adjusted elasticities
# use removed country function as reference
def adjusted_elas(mineral):
    if mineral == 'nickel':
        countries = ['Indonesia','Russia','Philippines']
    elif mineral == 'lithium':
        countries = ['Australia','Chile','China']
    elif mineral == 'cobalt':
        countries = ['Australia','DRC','Russia']
    elif mineral == 'copper':
        countries = ['United States','Chile','Peru','China']
    elas_lst = []
    
    market_lst = market(mineral,False)
    social_lst = social(countries,False)
    policy_lst = policy(countries,False)
    for i in range(len(market_lst)):
        elas = (market_lst[i]*(1-social_lst[i])*(policy_lst[i]))
        elas_lst.append(elas)
        print(f'Adjusted elasticity of {countries[i]} is {elas:.3e}')
    abs_elas = np.absolute(elas_lst)
    imax = np.argmax(abs_elas)
    removed_country = []
    for j in range(len(elas_lst)):
        if abs_elas[j] < 0.01*abs_elas[imax]:
            removed_country.append(countries[j])
            print(f'{countries[j]} will not be responsive to demand shock')
    if len(removed_country) == 0:
        print(f'All countries will respond to demand shock')
    # elas_lst.insert(-1,removed_country)
    largest_country = countries[imax]
    print(f'{largest_country} will respond the most to demand shock')
    return (elas_lst, removed_country)


# evaluates environmental impacts of responding countries
def environmental(mineral,removed_country,demand,plot=True,sensitivity=False,north_america = False):
    # USGS world total mineral supply for 2024 in metric tons
    if mineral == 'nickel':
        supply = 3700000
        grade = 0.665  # average nickel grade in percent
    elif mineral == 'lithium':
        supply = 240000
        grade = 0.53    # average lithium grade in percent
    elif mineral == 'cobalt':
        supply = 290000
        grade = 0.28   # average cobalt grade in percent
    elif mineral == 'copper':
        supply = 23000000
        grade = 1.09   # average copper grade in percent
    production = demand - supply
    if north_america:
        production = 0.5*(demand - supply)
    threshold_df = threshold()
    median_prod = np.array(threshold_df[threshold_df['Mineral']==mineral.capitalize()])[0,1]
    # determine if new mines are needed to address gap between demand and supply
    if production <= median_prod:
        print('Exisiting mines can meet the demand scenario')
        print('Only extractive emissions will be considered here')
    else:
        print('New mines will be needed to meet this demand scenario')
    # determine amount of mineral allocated to leading supplying countries
    lst = future_supply_allocation_function(production, mineral, removed_country)
    countrylst = [i[0] for i in lst]
    supplylst = [i[1] for i in lst]
    if north_america:
        countrylst = ['North America']
        supplylst = [production]
    # calculate surface area resulted from open pit mining in each country
    openpit = []
    surfarea = []
    if north_america:
        # average open pit mine percentage for US + Canada is 47.65%
       openpit = [production * 0.4765] 
       # cap ore production of each mine at 1000 million tons
       open_mine_num = math.ceil(openpit[0]/(grade/100)/(10**9))
       print('Total number of open pit mines: ',open_mine_num)
       surfarea = [open_mine_num*calculate_mining_area(openpit[0]/open_mine_num/1000000/(grade/100))]
    else:
        for i in range(len(lst)):
            if sensitivity:
                openpit = supplylst
            else:
                openpit.insert(i,split_prod(supplylst[i],countrylst[i])[1])
            # cap ore production of each mine at 1000 million tons
            open_mine_num = math.ceil(openpit[i]/(grade/100)/(10**9))
            print('Total number of open pit mines: ',open_mine_num)
            surfarea.insert(i,open_mine_num*calculate_mining_area(openpit[i]/open_mine_num/1000000/(grade/100))) # convert to million ton ore
            print('Estimated surface area for mining',surfarea)
    GHG_per_ton_lst = []
    # evaluate environmental impact from mineral extraction and land clearing
    for i in range(len(countrylst)):
        print(f'Evaluate GHG emissions for {countrylst[i]}')
        if supplylst[i] <= median_prod:
            print('Exisiting mines can meet the demand scenario')
            print('Only extractive emissions will be considered here')
        if mineral == 'nickel':
            mining_GHG = nickel_mining_burden(supplylst[i],countrylst[i])
        elif mineral == 'cobalt':
            mining_GHG = cobalt_mining_burden(supplylst[i],countrylst[i])
        elif mineral == 'lithium' and north_america==False:
            mining_GHG = lithium_mining_burden(supplylst[i],countrylst[i],sensitivity)
        elif mineral == 'lithium' and north_america:
            #mining_GHG_spod = lithium_mining_burden(0.5*supplylst[i],'North America',sensitivity)
            mining_GHG = lithium_mining_burden(supplylst[i],'Chile',sensitivity)
            #mining_GHG = mining_GHG_spod + mining_GHG_brine
        elif mineral == 'copper':
            mining_GHG = copper_mining_burden(supplylst[i],countrylst[i])
        # Chile's lithium production from brine will not result in land use GHG emission
        if north_america:
            #carbon_GHG = round(open_impact(countrylst[i],0.5*surfarea[i]),-5)
            carbon_GHG = 0
        elif supplylst[i] > median_prod and not (countrylst[i]=='Chile' and mineral == 'lithium' and sensitivity == False):
            carbon_GHG = round(open_impact(countrylst[i],surfarea[i]),-5)
        else:
            carbon_GHG = 0
        carbon_unit = carbon_GHG/supplylst[i]
        print(f'GHG in grams per ton {mineral} from land clearing in {countrylst[i]}: {carbon_unit:.2e}')
        total_GHG = round(carbon_GHG + mining_GHG,-5)
        print(f'Total GHG in grams for {mineral} mining in {countrylst[i]}: {total_GHG:.2e}')
        unit_GHG = total_GHG / supplylst[i]
        print(f'GHG in grams per ton of {mineral}: {unit_GHG:.4e}')
        GHG_per_ton_lst.append(unit_GHG)
    country_num = len(supplylst)
    weighted_GHG_ton = 0
    for i in range(country_num):
        percent = supplylst[i] /sum(supplylst)
        weighted_GHG_ton += percent*GHG_per_ton_lst[i]
        percentage = percent *100
        print(f'Contribution from {countrylst[i]} is {percentage:.2f} %')
    print(f'Weighted GHG per ton of {mineral} is {weighted_GHG_ton} g CO2 eq')


# main function
if __name__ == '__main__':
    (input_mineral,input_year,input_demand,countries) = set_input()
    market(input_mineral)
    social(countries)
    policy(countries)
    (elas_lst, removed_country) = adjusted_elas(input_mineral)
    environmental(input_mineral,removed_country,input_demand,plot=False,sensitivity=False,north_america=False)