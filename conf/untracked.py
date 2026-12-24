# Leagues the site doesn't track, for labeling teams that show up as opponents (added Dec. 24, 2026).
# "current": True when a 2026-27 source (current standings page or this season's news) shows the membership;
# False when it comes from an older list (Wikipedia pages that may be out of date). Only teams in our data are listed.
UNTRACKED = [
 {"name": "Apollo", "current": True, "source": "High School on SI 2026-27 Illinois standings",
  "teams": ["Charleston", "Effingham", "Mattoon", "Mt. Zion", "Taylorville"]},
 {"name": "Western Illinois Valley", "current": True, "source": "High School on SI 2026-27 league standings",
  "teams": ["Carrollton", "Greenfield/Northwestern", "Jacksonville Routt", "North Greene", "Triopia", "Winchester West Central"]},
 {"name": "Big Twelve", "current": True, "source": "High School on SI 2026-27 standings for Danville and Centennial; Wikipedia for the rest",
  "teams": ["Danville", "Champaign Centennial", "Champaign Central", "Peoria"]},
 {"name": "Lincoln Prairie", "current": True, "source": "Wikipedia, membership list updated for 2026-27",
  "teams": ["Arcola", "Argenta-Oreana", "Arthur-Lovington-Atwood-Hammond", "Cerro Gordo/Bement", "Decatur Unity Christian", "Fisher", "Heritage", "Okaw Valley", "Sullivan", "Villa Grove"]},
 {"name": "Sangamo", "current": True, "source": "2025-26 conference results in the Springfield State Journal-Register and MaxPreps",
  "teams": ["Athens", "Auburn", "New Berlin", "Petersburg PORTA", "Pleasant Plains", "Riverton", "Williamsville"]},
 {"name": "Central Illinois", "current": False, "source": "Wikipedia, list from 2023",
  "teams": ["Central A&M", "Clinton", "Macon Meridian", "Shelbyville", "Tuscola", "Warrensburg-Latham"]},
 {"name": "Illini Prairie", "current": False, "source": "Wikipedia, 2021-22 list",
  "teams": ["Bloomington Central Catholic", "Champaign St. Thomas More", "Paxton-Buckley-Loda", "Rantoul", "St. Joseph-Ogden", "Tolono Unity"]},
 {"name": "Central State Eight", "current": False, "source": "Wikipedia, 2024-25 list",
  "teams": ["Chatham Glenwood", "Decatur MacArthur", "Jacksonville", "Lincoln", "Normal U-High", "Rochester", "Springfield"]},
 {"name": "Heart of Illinois", "current": False, "source": "Wikipedia, older list",
  "teams": ["Heyworth", "LeRoy"]},
 {"name": "Vermilion Valley", "current": False, "source": "Wikipedia, list from about 2021",
  "teams": ["Bismarck-Henning-Rossville-Alvin", "Catlin Salt Fork", "Chrisman", "Danville Schlarman", "Georgetown-Ridge Farm"]},
]
STATES = {"MO.": "Missouri", "KY.": "Kentucky", "IN.": "Indiana", "TN.": "Tennessee", "TX.": "Texas", "FL.": "Florida", "AL.": "Alabama", "NY.": "New York",
          "IA.": "Iowa", "WI.": "Wisconsin", "AR.": "Arkansas", "GA.": "Georgia", "OH.": "Ohio", "MI.": "Michigan"}
