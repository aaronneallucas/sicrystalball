# Conference/division membership, typed from abvstandings.html (2026-27)
M = {
 "SIRR": {"Mississippi": ["Anna-Jonesboro","Benton","Du Quoin","Nashville","Pinckneyville","West Frankfort"],
          "Ohio": ["Carterville","Harrisburg","Herrin","Massac County","Murphysboro","Salem"]},
 "Black Diamond": {"East": ["Fairfield","Flora","Hamilton County","Edwards County","Eldorado","Carmi-White County"],
                   "West": ["Sesser-Valier","Trico","Goreville","Vienna","Zeigler-Royalton","Christopher","Johnston City"]},
 "Cahokia": {"Mississippi": ["Centralia","Breese Central","Civic Memorial","Freeburg","Waterloo","Columbia","Jerseyville"],
             "Illinois": ["Sparta","Chester","Wesclin","Okawville","Red Bud","Carlyle","East Alton-Wood River"],
             "Kaskaskia": ["New Athens","Marissa/Coulterville","Valmeyer","Lebanon","Steeleville","Dupo"]},
 "Egyptian Illini": {"": ["Patoka/Odin","CHBC","Martinsville","St. Elmo/Brownstown","Ramsey","Mulberry Grove"]},
 "Gateway Metro": {"": ["Belleville Althoff","Alton Marquette","Maryville Christian","Glen Carbon Father McGivney","Centralia CORL","Edwardsville Metro-East Lutheran"]},
 "Greater Egyptian": {"": ["Norris City-Omaha-Enfield","Hardin County","Thompsonville","Gallatin County","Crab Orchard","Galatia","Pope County","Carrier Mills-Stonefort"]},
 "Little Illini": {"": ["Paris","Mt. Carmel","Casey-Westfield","Robinson","Lawrenceville","Newton","Richland County","Marshall"]},
 "Midland Trail": {"": ["Wayne City","Waltonville","Patoka/Odin","Webber Township","Woodlawn","Red Hill","Sandoval","Cisne","Grayville"]},
 "National Trail": {"": ["Effingham St. Anthony","Altamont","Dieterich","North Clay","Cumberland","CHBC","Neoga","South Central","Windsor/Stewardson-Strasburg","St. Elmo/Brownstown"]},
 "South Central": {"": ["Staunton","Pana","Greenville","Piasa Southwestern","Vandalia","Litchfield","Hillsboro","North Mac","Gillespie","Carlinville"]},
 "South Egyptian": {"": ["Ullin Century","Cobden","Mounds Meridian","Carterville Agape Christian","Dongola","Shawnee","Elverado","Joppa-Maple Grove","Egyptian"]},
 # added Dec. 24 from the score files; membership from Wikipedia (2026-27); remaining league games from MaxPreps (schedules_other/maxpreps_swc_s7.txt)
 "Southwestern": {"": ["Alton","Belleville East","Belleville West","Collinsville","East St. Louis","Edwardsville","Granite City","Mascoutah","O'Fallon","Triad"]},
 "South Seven": {"": ["Cahokia","Carbondale","Highland","Marion","Mt. Vernon"]},
 # Chicago-area leagues inferred from the Sun-Times league headings (conf/build_suntimes_membership.py); standings only for now
 **{L: ds for L, ds in __import__("json").load(open(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "suntimes_membership.json"))).items()},
 "Independents": {"": ["Arcola","Breese Mater Dei","Bunker Hill","Cairo","Central A&M","Hardin Calhoun","Macon Meridian","Nokomis","Oblong/Palestine/Hutsonville","Okaw Valley","Roxana","St. Joseph-Ogden","Teutopolis","Tolono Unity","Tuscola","Waterloo Gibault"]},
}

# leagues with results but no remaining schedule: shown in Standings, left out of title simulations and the title backtest
import json as _j, os as _o
SUNTIMES_LEAGUES = set(_j.load(open(_o.path.join(_o.path.dirname(_o.path.abspath(__file__)), "suntimes_membership.json"))))
STANDINGS_ONLY = set(SUNTIMES_LEAGUES)
# leagues whose membership changed for 2026-27: past seasons would be scored with the wrong members, so the title backtest skips them
NO_BACKTEST = {"Southwestern", "South Seven"} | SUNTIMES_LEAGUES
