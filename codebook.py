"""Code -> label look-ups and column metadata, from the UCI dataset 697 documentation."""

MARITAL = {1: "Single", 2: "Married", 3: "Widower", 4: "Divorced", 5: "Facto union", 6: "Legally separated"}

APPLICATION_MODE = {
    1: "1st phase - general contingent", 2: "Ordinance No. 612/93", 5: "1st phase - special contingent (Azores)",
    7: "Holders of other higher courses", 10: "Ordinance No. 854-B/99", 15: "International student (bachelor)",
    16: "1st phase - special contingent (Madeira)", 17: "2nd phase - general contingent",
    18: "3rd phase - general contingent", 26: "Ordinance No. 533-A/99, item b2 (different plan)",
    27: "Ordinance No. 533-A/99, item b3 (other institution)", 39: "Over 23 years old", 42: "Transfer",
    43: "Change of course", 44: "Technological specialization diploma holders",
    51: "Change of institution/course", 53: "Short cycle diploma holders",
    57: "Change of institution/course (international)"}

COURSE = {
    33: "Biofuel Production Technologies", 171: "Animation and Multimedia Design", 8014: "Social Service (evening)",
    9003: "Agronomy", 9070: "Communication Design", 9085: "Veterinary Nursing", 9119: "Informatics Engineering",
    9130: "Equinculture", 9147: "Management", 9238: "Social Service", 9254: "Tourism", 9500: "Nursing",
    9556: "Oral Hygiene", 9670: "Advertising and Marketing Management", 9773: "Journalism and Communication",
    9853: "Basic Education", 9991: "Management (evening)"}

NATIONALITY = {
    1: "Portuguese", 2: "German", 6: "Spanish", 11: "Italian", 13: "Dutch", 14: "English", 17: "Lithuanian",
    21: "Angolan", 22: "Cape Verdean", 24: "Guinean", 25: "Mozambican", 26: "Santomean", 32: "Turkish",
    41: "Brazilian", 62: "Romanian", 100: "Moldovan", 101: "Mexican", 103: "Ukrainian", 105: "Russian",
    108: "Cuban", 109: "Colombian"}

# code: (label, ordered level). The five levels are this project's own grouping of the source codes.
B, I, S, P, H = "Basic or less", "Incomplete secondary", "Secondary", "Post-secondary / technical", "Higher education"
QUALIFICATION = {
    1: ("Secondary education - 12th year or equivalent", S), 2: ("Higher education - bachelor's", H),
    3: ("Higher education - degree", H), 4: ("Higher education - master's", H), 5: ("Higher education - doctorate", H),
    6: ("Frequency of higher education", P), 9: ("12th year - not completed", I), 10: ("11th year - not completed", I),
    11: ("7th year (old)", B), 12: ("Other - 11th year", I), 13: ("2nd year complementary high school", I),
    14: ("10th year", I), 15: ("10th year - not completed", I), 18: ("General commerce course", S),
    19: ("Basic education 3rd cycle (9th-11th year)", B), 20: ("Complementary high school course", S),
    22: ("Technical-professional course", P), 25: ("Complementary high school - not concluded", I),
    26: ("7th year of schooling", B), 27: ("2nd cycle of the general high school course", I),
    29: ("9th year - not completed", B), 30: ("8th year of schooling", B),
    31: ("General course of administration and commerce", S), 33: ("Supplementary accounting and administration", S),
    35: ("Cannot read or write", B), 36: ("Can read without 4th year", B), 37: ("Basic education 1st cycle", B),
    38: ("Basic education 2nd cycle", B), 39: ("Technological specialization course", P),
    40: ("Higher education - degree (1st cycle)", H), 41: ("Specialized higher studies course", H),
    42: ("Professional higher technical course", P), 43: ("Higher education - master's (2nd cycle)", H),
    44: ("Higher education - doctorate (3rd cycle)", H)}

_GROUPS = {
    0: "Student", 1: "Managers and executives", 2: "Professionals", 3: "Technicians", 4: "Administrative staff",
    5: "Services and sales", 6: "Skilled agriculture", 7: "Skilled industry and crafts", 8: "Machine operators",
    9: "Unskilled workers", 10: "Armed forces", 90: "Other situation"}
_OCC = {
    101: "Armed forces officers", 102: "Armed forces sergeants", 103: "Other armed forces personnel",
    112: "Directors of administrative and commercial services", 114: "Hotel, catering, trade directors",
    121: "Physical sciences, mathematics, engineering specialists", 122: "Health professionals", 123: "Teachers",
    124: "Finance, accounting, administration specialists", 125: "ICT specialists",
    131: "Intermediate science and engineering technicians", 132: "Intermediate health technicians",
    134: "Intermediate legal, social, sports, cultural technicians", 135: "ICT technicians",
    141: "Office workers and data processing operators", 143: "Data, accounting, statistical operators",
    144: "Other administrative support staff", 151: "Personal service workers", 152: "Sellers",
    153: "Personal care workers", 154: "Protection and security personnel",
    161: "Market-oriented farmers and skilled agricultural workers", 163: "Subsistence farmers, fishers, gatherers",
    171: "Skilled construction workers (not electricians)", 172: "Skilled metallurgy workers",
    173: "Skilled printing, precision and artisan workers", 174: "Skilled electricity and electronics workers",
    175: "Food, wood, clothing and other industry workers", 181: "Fixed plant and machine operators",
    182: "Assembly workers", 183: "Vehicle and mobile equipment drivers", 191: "Cleaning workers",
    192: "Unskilled agriculture, fishery, forestry workers",
    193: "Unskilled extractive, construction, manufacturing, transport workers", 194: "Meal preparation assistants",
    195: "Street vendors and street service providers"}


def _major(code):
    """Three-digit codes are sub-groups: 10x = armed forces, 1gx = major group g."""
    if code in _GROUPS:
        return _GROUPS[code]
    g = (code // 10) % 10
    return _GROUPS[10 if g == 0 else g]


OCCUPATION = {c: (l, _major(c)) for c, l in {**_GROUPS, **_OCC}.items()}

QUALIFICATION_UNKNOWN = 34   # source label: "Unknown"
OCCUPATION_BLANK = 99        # source label: "(blank)"

# clean name: (source name, feature group, first available, description)
_t0, _s1, _s2 = "enrolment", "end of semester 1", "end of semester 2"
COLUMNS = {
    "marital_status": ("Marital status", "Demographic", _t0, "Marital status code"),
    "application_mode": ("Application mode", "Application", _t0, "Admission route code"),
    "application_order": ("Application order", "Application", _t0, "Preference order, 0 = first choice, 9 = last"),
    "course": ("Course", "Application", _t0, "Degree programme code"),
    "daytime_attendance": ("Daytime/evening attendance", "Application", _t0, "1 = daytime, 0 = evening"),
    "previous_qualification": ("Previous qualification", "Application", _t0, "Qualification held before enrolment"),
    "previous_qualification_grade": ("Previous qualification (grade)", "Application", _t0, "Grade, 0-200"),
    "nationality": ("Nacionality", "Demographic", _t0, "Nationality code"),
    "mother_qualification": ("Mother's qualification", "Socio-economic", _t0, "Code; NULL = unknown"),
    "father_qualification": ("Father's qualification", "Socio-economic", _t0, "Code; NULL = unknown"),
    "mother_occupation": ("Mother's occupation", "Socio-economic", _t0, "Code; NULL = blank"),
    "father_occupation": ("Father's occupation", "Socio-economic", _t0, "Code; NULL = blank"),
    "admission_grade": ("Admission grade", "Application", _t0, "Grade, 0-200"),
    "displaced": ("Displaced", "Demographic", _t0, "1 = lives away from home"),
    "special_needs": ("Educational special needs", "Demographic", _t0, "1 = yes"),
    "debtor": ("Debtor", "Socio-economic", _t0 + " (date not documented)", "1 = has debt"),
    "tuition_up_to_date": ("Tuition fees up to date", "Socio-economic", _t0 + " (date not documented)", "1 = yes"),
    "gender_male": ("Gender", "Demographic", _t0, "1 = male, 0 = female"),
    "scholarship_holder": ("Scholarship holder", "Socio-economic", _t0, "1 = yes"),
    "age_at_enrollment": ("Age at enrollment", "Demographic", _t0, "Age in years"),
    "international": ("International", "Demographic", _t0, "1 = international student"),
}
for _n, _w, _when in ((1, "1st", _s1), (2, "2nd", _s2)):
    for _k, _d in (("credited", "Units credited"), ("enrolled", "Units enrolled"),
                   ("evaluations", "Evaluations taken"), ("approved", "Units approved"),
                   ("grade", "Mean grade, 0-20; 0 = no unit approved"),
                   ("without evaluations", "Units without evaluations")):
        COLUMNS[f"sem{_n}_{_k.replace(' ', '_')}"] = (f"Curricular units {_w} sem ({_k})", "Academic", _when, _d)
COLUMNS.update({
    "unemployment_rate": ("Unemployment rate", "Macro-economic", _t0, "Percent"),
    "inflation_rate": ("Inflation rate", "Macro-economic", _t0, "Percent"),
    "gdp": ("GDP", "Macro-economic", _t0, "GDP value as given in the source"),
    "target": ("Target", "Target", "end of normal course duration", "Dropout / Enrolled / Graduate"),
})
