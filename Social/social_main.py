import pandas as pd
import os

# calcualte social adjustment
# Si = Nc / (MS * FS)
def s_cons():
    cwd = os.getcwd()
    # import environmental conflicts related to extractive activities by country from EJ Atlas
    filename = cwd + '/Social/country_conflicts.csv'
    df_conflicts = pd.read_csv(filename,usecols = ['Country','Number after 1990'])

    # import freedom of speech rating in each country from Global Protest Tracker
    filename1 = cwd + '/Social/Global Protest Tracker.csv'
    df1 = pd.read_csv(filename1)
    df_freedom = pd.concat([df1['Country'],df1['Freedom Rating (Status)']],axis=1)
    # assign Free=3,Partly Free=2,Not Free=1
    df_freedom.loc[df_freedom['Freedom Rating (Status)'] == 'Free', 'Freedom Rating (Status)'] = 3
    df_freedom.loc[df_freedom['Freedom Rating (Status)'] == 'Partly free', 'Freedom Rating (Status)'] = 2
    df_freedom.loc[df_freedom['Freedom Rating (Status)'] == 'Partly Free', 'Freedom Rating (Status)'] = 2
    df_freedom.loc[df_freedom['Freedom Rating (Status)'] == 'Not free', 'Freedom Rating (Status)'] = 1
    # take Peru as a partly free country
    df_freedom.loc[df_freedom['Country']=='Peru','Freedom Rating (Status)'] =2
    # take Philippines as a partly free country
    df_freedom.loc[len(df_freedom)] = ['Philippines',2]
    # take DRC as a not free country
    df_freedom.loc[len(df_freedom)] = ['DRC',1]
    df_freedom = df_freedom.drop_duplicates()

    # import mining activity share by area
    filename2 = cwd + '/Social/mining activity.csv'
    df_activity = pd.read_csv(filename2).iloc[:-1]
    # add Philippines mining area share in %
    df_activity.loc[len(df_activity)] = ['Philippines',0.38]
    # add DRC mining area share in %
    df_activity.loc[len(df_activity)] = ['DRC',0.64]

    # calculate social adjustement score
    countries = ['Indonesia','Russia','Philippines','Australia','DRC','Chile','China','United States','Peru']
    social_data = []
    for country in countries:
        conflicts = df_conflicts.loc[df_conflicts['Country'] == country]['Number after 1990'].values[0]
        freedom = df_freedom.loc[df_freedom['Country'] == country]['Freedom Rating (Status)'].item()
        activity = df_activity.loc[df_activity['Country'] == country]['Mining activity percentage (%)'].item()
        social_score = round(conflicts/(freedom*activity/100),2)
        social_data.append([country,conflicts,freedom,activity,social_score])
    social_adj = pd.DataFrame(social_data,columns=['Country Name','Conflicts Number','Freedom Score','Activity Share(%)','Social Adjustment'])
    #print(social_adj)
    return social_adj

if __name__ == '__main__':
    s_cons()