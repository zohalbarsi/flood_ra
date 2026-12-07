# Florence flood maps, NC block groups (counts only)

Flood groups per map (step 02's block-group share flooded): not flooded (share 0), light (below the median of the flooded block groups), heavy (the median or more). Figure: `output/figures/flood_maps.png`.

## Block groups per group

```
 measure  not flooded  light  heavy  no data
  asu_s1           91   1085   1085        0
     gfd         1854    203    204        0
nc_fldex         1020    605    606       30
  sfincs         1097    582    582        0
```

## How many maps agree

```
 maps  heavily flooded in that many maps  flooded (light or heavy) in that many maps
    0                               1050                                          77
    1                                515                                         742
    2                                254                                         474
    3                                314                                         610
    4                                128                                         358
```

## Same group in two maps (share of block groups both maps cover)

```
         asu_s1 gfd nc_fldex sfincs
  asu_s1        14%      36%    40%
     gfd    14%          53%    57%
nc_fldex    36% 53%             64%
  sfincs    40% 57%      64%       
```
