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

## 1. Who exits (2017 cohort, not found in 2024)

Shares of each 2017 characteristic among households still found in 2024 (stayers) and not found (exiters); gap: exiters minus stayers, in percentage points. Last columns, one per flood measure: the gap in flooded block groups (light or heavy) minus the gap in non-flooded ones. Near 0 means exits select the same households in flooded and comparison areas. 2019: `flood_selection.csv`.

```
           characteristic         value stayers exiters   gap asu_s1   gfd nc_fldex sfincs
      race (first person)         white   81.2%   76.6%  -4.6   +6.6  +3.9     +2.5   +2.4
      race (first person)         black    8.9%   11.0%  +2.1   -8.8  -2.4     -1.8   -1.8
      race (first person)      hispanic    3.9%    5.5%  +1.7   +0.6  -0.9     -0.2   -0.4
      race (first person)         asian    1.4%    1.7%  +0.4   +0.6  -0.3     -0.3   -0.3
      race (first person)         other    0.7%    0.8%  +0.1   -0.1  -0.1     -0.1   -0.0
      race (first person)       unknown    4.0%    4.3%  +0.3   +1.1  -0.2     -0.1   +0.0
               head's age      under 35   12.4%   27.7% +15.3  -10.3  -8.9     -7.0   -7.7
               head's age         35-44   15.3%   16.6%  +1.3   +3.1  -0.4     +0.7   +0.3
               head's age         45-54   20.4%   16.5%  -3.9   +5.6  +2.9     +2.3   +1.7
               head's age         55-64   22.2%   15.8%  -6.4   +0.8  +3.5     +2.1   +2.4
               head's age   65 and over   29.7%   23.4%  -6.3   +0.8  +2.8     +1.9   +3.2
          income quartile    1 (lowest)   19.5%   38.8% +19.3   -9.8  -9.7     -5.8   -5.0
          income quartile             2   23.7%   28.7%  +5.0   -1.4  +1.7     +0.4   -0.4
          income quartile             3   26.7%   19.5%  -7.2   -0.9  +6.1     +1.6   +0.2
          income quartile   4 (highest)   30.1%   13.0% -17.1  +12.1  +1.9     +3.8   +5.2
                   tenure         owner   81.1%   49.6% -31.5   +9.4 +11.3     +7.6   +9.2
                   tenure        renter    6.6%   23.1% +16.5  -10.9 -12.0    -11.3  -13.5
                   tenure       unknown   12.3%   27.2% +14.9   +1.6  +0.8     +3.8   +4.3
                 children with children   39.1%   16.1% -23.0   +6.9  +1.7     +1.1   +0.9
                 children   no children   60.9%   83.9% +23.0   -6.9  -1.7     -1.1   -0.9
years at the 2017 address           0-1    9.0%   27.2% +18.2   -6.1  -4.9     -4.3   -4.9
years at the 2017 address           2-4   11.0%   16.6%  +5.6   +2.8  -1.5     -0.0   +0.3
years at the 2017 address           5-9   19.5%   21.4%  +2.0   +3.4  -1.2     +0.8   +1.1
years at the 2017 address    10 or more   60.5%   34.7% -25.8   -0.0  +7.6     +3.6   +3.6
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
