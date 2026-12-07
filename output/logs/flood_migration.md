# Florence flooding and migration, NC flood counties (counts and shares only)

Flood groups, for each measure (step 02's block-group share flooded): **not flooded** (share 0), **light** (below the median of the flooded block groups), **heavy** (the median or more). The comparison is the non-flooded block groups of the same 34 counties. infoUSA year t compares the t-1 and t files and MIGRATE year t holds the moves from t-1 to t, so 2019 is the first year after the flood (September 2018); 'before' pools 2016-2018. Timing check: 2018 file: 0.0% of primary families last confirmed after August 2018; 99% by 201807; 2019 file: 0.0% of primary families last confirmed after August 2019; 99% by 201906.

## Sample

2017 households: the 2017 cohort (primary families in NC, `cohort_panel.py`) living in a flood block group in 2017.

```
 measure       group block groups 2017 households
  asu_s1 not flooded           91          53,864
  asu_s1       light        1,085         739,347
  asu_s1       heavy        1,085         719,645
     gfd not flooded        1,854       1,233,849
     gfd       light          203         139,458
     gfd       heavy          204         139,549
nc_fldex not flooded        1,020         693,375
nc_fldex       light          605         437,843
nc_fldex       heavy          606         355,585
  sfincs not flooded        1,097         741,794
  sfincs       light          582         414,745
  sfincs       heavy          582         356,317
```

Block groups each map calls flooded (light or heavy): asu_s1 2,170 of 2,261 (96%); gfd 407 of 2,261 (18%); nc_fldex 1,211 of 2,231 (54%); sfincs 1,164 of 2,261 (51%). With asu_s1 the comparison group is under a tenth of the block groups (91), too small to rely on.

## 1. Who exits (2017 cohort, not found in 2024)

Exit rate: share of the 2017 households of that type not found in 2024. One column per flood measure: the exit rate in flooded block groups (light or heavy) minus the rate for the same type of household in non-flooded ones, in points. Read within a characteristic: if, say, owners and renters show about the same number, flooding did not change which of them left the data. A shift shared by every value of a characteristic (and by the all-households row) comes from other differences between the areas, such as fewer renters in flooded ones; characteristics are taken one at a time. `flood_selection.csv` adds 2019 and, for checking balance, each type's share of all households and of those still found, by area.

```
           characteristic         value exit rate asu_s1  gfd nc_fldex sfincs
           all households                   36.3%   -0.2 -1.7     -1.6   -2.9
      race (first person)         white     34.9%   +2.2 -0.5     -0.7   -2.0
      race (first person)         black     41.3%  -10.8 -6.3     -3.4   -4.4
      race (first person)      hispanic     44.9%   +2.1 -3.3     -1.4   -4.4
      race (first person)         asian     41.9%   +7.4 -4.2     -3.0   -1.1
      race (first person)         other     40.5%   -0.3 -4.1     -2.4   -2.0
      race (first person)       unknown     38.1%   +5.0 -3.1     -1.9   -2.4
               head's age      under 35     56.0%  -10.0 -6.9     -5.3   -8.1
               head's age         35-44     38.2%   +4.1 -1.9     -0.3   -2.3
               head's age         45-54     31.5%   +4.3 +1.8     +1.2   -0.7
               head's age         55-64     28.8%   +1.5 +3.1     +1.7   +0.9
               head's age   65 and over     30.9%   +2.7 +1.8     +1.3   +0.9
          income quartile    1 (lowest)     53.1%   -6.8 -5.6     -5.1   -6.8
          income quartile             2     40.8%   -5.3 -0.2     -1.7   -4.1
          income quartile             3     29.4%   +2.4 +4.5     +0.6   -1.7
          income quartile   4 (highest)     19.7%   -0.2 +4.4     +1.4   -0.6
                   tenure         owner     25.8%   +3.2 +3.3     +2.3   +2.0
                   tenure        renter     66.5%   -5.3 -1.5     -0.3   +0.3
                   tenure       unknown     55.8%   -3.5 -0.2     +0.4   -0.6
                 children with children     19.0%   +0.7 -1.1     -0.4   -1.0
                 children   no children     43.9%   -3.7 -2.6     -2.0   -3.3
years at the 2017 address           0-1     63.2%   -4.8 -4.3     -2.2   -4.0
years at the 2017 address           2-4     46.2%   +5.7 -4.1     -0.9   -1.2
years at the 2017 address           5-9     38.5%   +3.5 -3.0     -0.6   -1.6
years at the 2017 address    10 or more     24.6%   +1.7 +2.8     +1.7   +0.8
```

### Before and after the flood

The same comparison over three years before the flood (2014 households, not found in 2017) and three years after it started (2017 households, not found in 2020), each with its own households' characteristics and block groups; gfd, nc_fldex, sfincs only (all four: `flood_selection.csv`). Read the change within a characteristic: if renters' change is larger than owners', flooding made renters more likely than owners to leave the data, compared with before. A change shared by every value (and by the all-households row) comes from other shifts, such as the household mix changing between the two periods; equal changes mean whatever differs between flooded and comparison areas in who exits was already there before the flood.

```
                                           gfd              nc_fldex              sfincs             
           characteristic         value before after change   before after change before after change
           all households                 -2.6  -2.4   +0.2     -2.7  -2.1   +0.6   -3.6  -2.8   +0.8
      race (first person)         white   -1.3  -1.3   -0.1     -1.5  -1.3   +0.1   -2.3  -1.9   +0.3
      race (first person)         black   -7.2  -4.4   +2.8     -5.5  -2.9   +2.6   -6.7  -3.2   +3.5
      race (first person)      hispanic   -1.7  -3.1   -1.4     -3.5  -2.7   +0.8   -4.5  -4.3   +0.2
      race (first person)         asian   -7.1  -5.0   +2.1     -5.0  -4.3   +0.8   -4.6  -2.9   +1.7
      race (first person)         other   -4.8  -4.2   +0.6     -4.5  -2.9   +1.6   -4.7  -3.5   +1.2
      race (first person)       unknown   -3.3  -4.0   -0.7     -2.4  -2.7   -0.3   -2.5  -3.1   -0.6
               head's age      under 35   -6.0  -6.4   -0.3     -5.9  -6.1   -0.2   -8.5  -7.7   +0.8
               head's age         35-44   -0.9  -0.6   +0.3     -0.7  +0.2   +0.9   -2.8  -1.7   +1.1
               head's age         45-54   +1.4  +1.8   +0.5     +0.7  +1.2   +0.5   -0.3  +0.1   +0.3
               head's age         55-64   +1.4  +2.0   +0.5     +0.4  +1.1   +0.7   +0.2  +0.8   +0.6
               head's age   65 and over   +0.6  -0.1   -0.7     -0.4  +0.1   +0.5   -0.2  +0.1   +0.3
          income quartile    1 (lowest)   -6.4  -5.5   +0.9     -5.7  -5.8   -0.1   -7.6  -6.5   +1.1
          income quartile             2   -0.5  -1.1   -0.6     -2.6  -2.0   +0.6   -4.9  -3.6   +1.3
          income quartile             3   +2.3  +2.1   -0.2     -0.1  -0.0   +0.0   -1.6  -1.8   -0.1
          income quartile   4 (highest)   +2.0  +2.6   +0.6     +0.9  +0.6   -0.3   +0.4  -0.5   -0.9
                   tenure         owner   +2.3  +1.7   -0.6     +1.5  +1.3   -0.2   +1.5  +1.5   +0.0
                   tenure        renter   -3.4  -2.2   +1.2     -1.6  -1.2   +0.4   -1.0  +0.4   +1.3
                   tenure       unknown   +0.2  -0.2   -0.4     +0.2  +0.2   -0.1   -0.3  -0.5   -0.2
                 children with children   -0.4  -0.3   +0.1     -0.0  +0.0   +0.1   -0.4  -0.2   +0.2
                 children   no children   -3.6  -3.8   -0.1     -3.3  -3.1   +0.3   -4.1  -3.7   +0.4
years at the 2017 address           0-1   -2.5  -4.3   -1.7     -0.5  -2.7   -2.2   -1.1  -3.3   -2.2
years at the 2017 address           2-4   -5.8  -3.3   +2.6     -5.1  -1.1   +4.0   -5.5  -1.0   +4.5
years at the 2017 address           5-9   -1.7  -1.8   -0.1     -0.6  -0.6   +0.0   -2.0  -1.5   +0.5
years at the 2017 address    10 or more   +1.2  +0.8   -0.4     +0.4  +0.7   +0.3   +0.2  +0.5   +0.3
```

## 2. Where the 2017 households are

Shares of the group's 2017 households: not found; moved (found at an address other than the 2017 one); in another county; in another state. 2018 is before the flood.

```
 measure       group households not found 2018 not found 2019 not found 2024 moved 2019 moved 2024 other county 2024 other state 2024
  asu_s1 not flooded     53,864          13.9%          19.9%          36.5%       9.1%      15.0%              8.0%             4.2%
  asu_s1       light    739,347          13.2%          19.7%          37.1%       9.3%      13.9%              6.7%             2.8%
  asu_s1       heavy    719,645          12.3%          18.0%          35.4%       8.4%      13.2%              6.3%             2.7%
     gfd not flooded  1,233,849          13.0%          19.3%          36.6%       8.9%      13.4%              6.5%             2.7%
     gfd       light    139,458          10.8%          15.8%          31.6%       7.7%      13.6%              6.4%             2.8%
     gfd       heavy    139,549          12.7%          18.5%          38.2%       9.4%      15.0%              7.3%             3.4%
nc_fldex not flooded    693,375          13.4%          20.2%          37.3%       9.4%      14.0%              6.8%             2.6%
nc_fldex       light    437,843          12.3%          18.0%          35.5%       8.9%      13.9%              6.9%             3.1%
nc_fldex       heavy    355,585          12.6%          18.1%          36.1%       7.7%      12.1%              5.3%             2.4%
  sfincs not flooded    741,794          13.5%          20.3%          37.7%       9.8%      14.5%              7.1%             2.9%
  sfincs       light    414,745          11.6%          16.9%          33.4%       7.9%      12.7%              6.2%             2.6%
  sfincs       heavy    356,317          12.7%          18.4%          36.6%       8.1%      12.9%              5.8%             2.7%
```

## 3. Year-to-year moves: infoUSA vs MIGRATE

Share leaving their block group in the year: infoUSA, primary families in a flood block group the year before; MIGRATE, people. Change: 2019 minus 2016-2018, in points; vs not flooded: the change minus the not-flooded change. All years: `flood_moves.csv` and `output/figures/flood_moves.png`.

```
                     infoUSA                            MIGRATE                            
 measure       group  before 2019 change vs not flooded  before  2019 change vs not flooded
  asu_s1 not flooded    4.9% 3.7%   -1.3                  13.7% 12.0%   -1.7               
  asu_s1       light    5.1% 3.9%   -1.2           +0.1   13.2% 11.6%   -1.6           +0.1
  asu_s1       heavy    4.3% 3.4%   -0.9           +0.4   11.6% 10.4%   -1.3           +0.4
     gfd not flooded    4.8% 3.7%   -1.1                  12.6% 11.1%   -1.5               
     gfd       light    3.5% 2.9%   -0.6           +0.5   10.4%  9.4%   -0.9           +0.6
     gfd       heavy    4.5% 3.8%   -0.8           +0.4   13.2% 12.0%   -1.2           +0.4
nc_fldex not flooded    5.1% 3.9%   -1.2                  13.2% 11.5%   -1.6               
nc_fldex       light    4.7% 3.6%   -1.1           +0.2   12.5% 11.0%   -1.5           +0.2
nc_fldex       heavy    3.8% 3.2%   -0.6           +0.6   10.9% 10.0%   -0.9           +0.7
  sfincs not flooded    5.4% 4.1%   -1.3                  13.6% 11.9%   -1.7               
  sfincs       light    4.0% 3.1%   -0.9           +0.4   11.2%  9.9%   -1.3           +0.4
  sfincs       heavy    3.9% 3.3%   -0.6           +0.7   11.4% 10.4%   -1.0           +0.8
```

### The same gap by year

Heavily flooded minus non-flooded block groups, share leaving the block group, in points, by year: stable before the flood means the 2019 change is not a continuing trend. Figure: `output/figures/flood_gaps.png`; light minus not flooded and the not-found gap: `flood_gaps.csv`.

```
      asu_s1             gfd         nc_fldex          sfincs        
year infoUSA MIGRATE infoUSA MIGRATE  infoUSA MIGRATE infoUSA MIGRATE
2011            -1.6            +0.4             -2.3            -2.6
2012    -0.7    -1.3    -0.5    +0.2     -0.9    -2.2    -1.2    -2.2
2013    -0.9    -1.9    -0.6    +0.4     -1.2    -2.2    -1.5    -2.4
2014    -0.9    -2.4    -0.6    +0.3     -1.4    -2.6    -1.5    -2.5
2015    -0.7    -2.1    -0.6    +0.6     -1.3    -2.6    -1.5    -2.6
2016    -0.8    -2.6    -0.3    +0.6     -1.4    -2.6    -1.6    -2.5
2017    -0.5    -1.8    -0.3    +0.7     -1.1    -2.2    -1.3    -2.2
2018    -0.8    -1.7    -0.3    +0.5     -1.4    -2.1    -1.6    -2.1
2019    -0.3    -1.6    +0.1    +0.9     -0.7    -1.6    -0.7    -1.5
2020    -0.5            -0.1             -1.0            -1.1        
2021    -0.6            -0.0             -1.1            -1.3        
2022    -0.4            -0.2             -1.1            -1.3        
2023    -0.1            -0.3             -0.9            -1.0        
2024    -0.0            -0.1             -0.6            -0.8        
```

As a ratio (heavily flooded rate divided by the non-flooded rate). Unlike the difference, it does not shrink when every group's rate falls.

```
      asu_s1             gfd         nc_fldex          sfincs        
year infoUSA MIGRATE infoUSA MIGRATE  infoUSA MIGRATE infoUSA MIGRATE
2011            0.89            1.03             0.84            0.83
2012    0.84    0.91    0.89    1.02     0.80    0.85    0.75    0.85
2013    0.82    0.87    0.87    1.03     0.75    0.85    0.71    0.83
2014    0.82    0.84    0.88    1.02     0.72    0.82    0.70    0.83
2015    0.86    0.86    0.88    1.05     0.74    0.82    0.72    0.82
2016    0.85    0.83    0.94    1.05     0.74    0.82    0.72    0.83
2017    0.88    0.87    0.92    1.05     0.74    0.83    0.72    0.84
2018    0.86    0.87    0.95    1.04     0.75    0.83    0.73    0.83
2019    0.93    0.86    1.02    1.08     0.82    0.87    0.82    0.87
2020    0.88            0.96             0.75            0.75        
2021    0.87            1.00             0.75            0.73        
2022    0.91            0.96             0.74            0.72        
2023    0.97            0.92             0.76            0.75        
2024    0.98            0.95             0.78            0.74        
```

## 4. By income (infoUSA)

Change in the share leaving their block group, 2019 minus 2016-2018, in points, by income quartile the year before (within-year rank among NC/SC primary families).

```
 measure income quartile not flooded heavy heavy minus not flooded
  asu_s1      1 (lowest)        -1.4  -1.1                    +0.3
  asu_s1               2        -1.0  -0.8                    +0.2
  asu_s1               3        -1.3  -0.8                    +0.5
  asu_s1     4 (highest)        -1.3  -0.7                    +0.5
     gfd      1 (lowest)        -1.5  -0.6                    +0.9
     gfd               2        -1.0  -0.7                    +0.3
     gfd               3        -1.0  -0.9                    +0.0
     gfd     4 (highest)        -0.9  -0.7                    +0.2
nc_fldex      1 (lowest)        -1.8  -0.9                    +0.9
nc_fldex               2        -1.1  -0.6                    +0.5
nc_fldex               3        -1.1  -0.5                    +0.5
nc_fldex     4 (highest)        -1.0  -0.5                    +0.4
  sfincs      1 (lowest)        -1.9  -0.8                    +1.1
  sfincs               2        -1.3  -0.6                    +0.8
  sfincs               3        -1.1  -0.5                    +0.6
  sfincs     4 (highest)        -1.0  -0.5                    +0.5
```

## 5. Who moves in (infoUSA)

In-movers: primary families in the block group that were not there the year before, as a share of its primary families; their mean income percentile (within-year rank among NC/SC primary families, 0-100; 50 = middle). `flood_inmovers.csv` also has every year and all households' percentile.

```
                     in-movers, share             their income percentile          
 measure       group           before  2019  2020                  before 2019 2020
  asu_s1 not flooded            23.6% 16.1% 21.8%                      42   44   42
  asu_s1       light            23.2% 17.1% 23.1%                      37   38   36
  asu_s1       heavy            21.0% 16.5% 21.6%                      40   40   38
     gfd not flooded            22.6% 16.8% 22.4%                      37   38   36
     gfd       light            18.8% 16.1% 21.0%                      42   41   40
     gfd       heavy            22.2% 16.8% 23.0%                      51   51   47
nc_fldex not flooded            23.3% 16.9% 23.0%                      37   38   37
nc_fldex       light            21.7% 16.9% 21.8%                      42   42   40
nc_fldex       heavy            21.0% 16.6% 22.0%                      36   35   34
  sfincs not flooded            23.7% 16.9% 23.2%                      38   40   38
  sfincs       light            20.5% 16.4% 20.6%                      38   38   38
  sfincs       heavy            21.0% 16.7% 22.5%                      39   39   36
```
