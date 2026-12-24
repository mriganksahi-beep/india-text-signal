"""Build reference/company_names.csv: the names by which news articles are tied to stocks.

Full names come from the index records of india-ml-vs-factors (every stock in the Nifty 500 at any time since March
2015). Short forms are added by hand below. Each name has a rule:

  anywhere   distinctive: counts wherever it appears
  local      counts only on a listed Indian website, because abroad it could mean something else
  weak       an ordinary word, or shared with a parent or product: counts only on a listed website AND next to a word such
             as 'shares', 'Ltd' or 'Q3'
  not        not a stock of ours: recognised so that it is not mistaken for one (e.g. 'HDFC Mutual Fund')

The author approves the list before any coverage is measured. Usage: python scripts/build_names.py
"""
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from textsignal.names import normalise  # noqa: E402

REF = ROOT.parent / "india-ml-vs-factors/data/reference"
FIX = {"NESCO": ["Nesco"], "MARICO": ["Marico"], "MAZDOCK": ["Mazagon Dock Shipbuilders"], "ZENSARTECH": ["Zensar Technologies"],
       "IRCTC": ["Indian Railway Catering and Tourism Corporation"], "PRSMJOHNSN": ["Prism Johnson", "Prism Cement"],
       "TATAMTRDVR": [], "HMVL": ["Hindustan Media Ventures"], "ORISSAMINE": ["Orissa Minerals Development Company"],
       "PFS": ["PTC India Financial Services"], "WABAG": ["VA Tech Wabag"], "HSCL": ["Himadri Speciality Chemical", "Himadri Chemicals"]}

ANYWHERE = """
ABB: ABB India | ABCAPITAL: AB Capital | ABFRL: ABFRL | ADANIPORTS: Adani Ports; APSEZ | AMBUJACEM: Ambuja Cement | APOLLOHOSP: Apollo Hospitals; Apollo Hospital
APOLLOTYRE: Apollo Tyre | ASHOKLEY: Ashok Leyland | AUROPHARMA: Aurobindo | BAJAJ-AUTO: Bajaj Auto | BAJAJCON: Bajaj Consumer | BAJAJHLDNG: Bajaj Holdings
BATAINDIA: Bata India | BHARATFIN: SKS Micro; SKS Microfinance; Bharat Financial | BHARTIARTL: Airtel | BHEL: BHEL | BPCL: BPCL; Bharat Petroleum
BRITANNIA: Britannia Industries | CENTURYTEX: Century Textiles | ABREL: Century Textiles; Century Textiles and Industries | CGPOWER: CG Power; Crompton Greaves
CHENNPETRO: Chennai Petroleum; CPCL | CHOLAFIN: Cholamandalam Investment; Cholamandalam Finance; Chola Finance | COCHINSHIP: Cochin Shipyard
COLPAL: Colgate Palmolive India; Colgate-Palmolive (India) | CONCOR: Container Corporation; Container Corp; Concor | CROMPTON: Crompton Consumer; Crompton Greaves Consumer
DHFL: DHFL; Dewan Housing; Dewan Housing Finance | DIVISLAB: Divi's Labs; Divi's Lab; Divis Laboratories; Divis Lab; Divis Labs | DIXON: Dixon Technologies | DMART: DMart; D-Mart
DRREDDY: Dr Reddy's; Dr Reddys; Dr Reddy's Labs; Dr Reddy | EDELWEISS: Edelweiss Financial | EICHERMOT: Eicher Motor | ETERNAL: Zomato | EXIDEIND: Exide Industries
FACT: Fertilisers and Chemicals Travancore; FACT Ltd | FORTIS: Fortis Healthcare; Fortis Hospitals | GICRE: GIC Re; General Insurance Corporation; General Insurance Corp
GLAXO: GlaxoSmithKline Pharma; GSK Pharma | GMRAIRPORT: GMR Infra; GMR Airports; GMR Airports Infrastructure | GODREJCP: Godrej Consumer | GRSE: Garden Reach Shipbuilders
GSKCONS: GSK Consumer; GlaxoSmithKline Consumer; GSK Consumer Healthcare | GUJENERGY: Gujarat Gas | GVKPIL: GVK Power | HAL: Hindustan Aeronautics | HCC: Hindustan Construction Company; Hindustan Construction
HCLTECH: HCL Tech; HCLTech | HDFC: HDFC Ltd; HDFC Limited; Housing Development Finance Corp | HDFCAMC: HDFC AMC; HDFC Asset Management | HDFCLIFE: HDFC Life; HDFC Standard Life | HDIL: HDIL
HEROMOTOCO: Hero Moto; Hero MotoCorp | HINDALCO: Hindalco | HINDPETRO: HPCL; Hindustan Petroleum | HINDUNILVR: HUL | HUDCO: HUDCO | HYUNDAI: Hyundai India; Hyundai Motor India
ICICIGI: ICICI Lombard; ICICI Lombard General | ICICILIFE: ICICI Prudential Life; ICICI Pru Life; ICICI Prudential Life Insurance | IDEA: Idea Cellular; Vodafone Idea; Voda Idea
IDFCFIRSTB: IDFC First | IFBIND: IFB Industries | IL&FSTRANS: IL&FS Transportation | INDHOTEL: Indian Hotels Company; Taj Hotels | INDIACEM: India Cement | INDIGO: InterGlobe Aviation; Interglobe
INDUSTOWER: Bharti Infratel; Indus Tower | IOC: Indian Oil; IndianOil; Indian Oil Corp; IOCL | IRB: IRB Infra; IRB Infrastructure | IRCTC: IRCTC | IREDA: IREDA | IRFC: IRFC | ISEC: ICICI Securities
J&KBANK: J&K Bank; Jammu and Kashmir Bank | JINDALSTEL: Jindal Steel and Power; Jindal Steel & Power; JSPL | JIOFIN: Jio Financial | JISLJALEQS: Jain Irrigation | JPASSOCIAT: Jaiprakash Associates; JP Associates
JUBLFOOD: Jubilant Food; Jubilant FoodWorks | JUBLPHARMA: Jubilant Life | JSWINFRA: JSW Infra | KALYANKJIL: Kalyan Jewellers | KOTAKBANK: Kotak Bank; Kotak Mahindra
LALPATHLAB: Dr Lal PathLabs; Lal PathLabs | LICHSGFIN: LIC Housing | LICI: Life Insurance Corporation; Life Insurance Corp | LODHA: Lodha Group; Lodha Developers; Macrotech | LT: Larsen & Toubro; Larsen Toubro; L&T; Larsen and Toubro
LTF: L&T Finance; L&T Fin; L&T Fin Holdings | LTM: LTIMindtree; L&T Infotech; Larsen & Toubro Infotech | LTTS: L&T Technology; LTTS; L&T Tech | M&M: Mahindra Mahindra; Mahindra and Mahindra | M&MFIN: Mahindra Finance; M&M Financial; Mahindra & Mahindra Financial
MANAPPURAM: Manappuram | MARUTI: Maruti; Maruti Suzuki | MAXHEALTH: Max Healthcare | MAZDOCK: Mazagon Dock | MCX: Multi Commodity Exchange | MFSL: Max Financial | MINDTREE: Mindtree | MOTHERSON: Motherson Sumi; Samvardhana Motherson
MOTILALOFS: Motilal Oswal | MPHASIS: Mphasis | MUTHOOTFIN: Muthoot Finance | NAM-INDIA: Reliance Nippon Life Asset; Reliance Nippon; Nippon Life India; Nippon Life AMC | NATIONALUM: Nalco; National Aluminium; National Aluminium Company
NAUKRI: Info Edge; Naukri.com | NBCC: NBCC | NCC: NCC Ltd; NCC Limited; Nagarjuna Construction | NESTLEIND: Nestle India | NIACL: New India Assurance | NLCINDIA: NLC India; Neyveli Lignite | NYKAA: Nykaa
OBEROIRLTY: Oberoi Realty | OFSS: Oracle Financial; Oracle Financial Services; OFSS | OLAELEC: Ola Electric | ONGC: ONGC; Oil and Natural Gas Corp; Oil and Natural Gas Corporation | PAYTM: Paytm; One97 Communications; One 97
PEL: Piramal Enterprises | PETRONET: Petronet LNG; Petronet | PFC: Power Finance Corp; Power Finance Corporation | PGHH: Procter & Gamble Hygiene; P&G Hygiene | PIDILITIND: Pidilite | PNB: Punjab National Bank | PNBHOUSING: PNB Housing
POLICYBZR: PB Fintech; Policybazaar; PolicyBazaar | POWERGRID: Power Grid Corporation; Power Grid Corp; PowerGrid | PVRINOX: PVR Inox; PVR Cinemas | RAMCOCEM: Ramco Cements; Ramco Cement | RCF: Rashtriya Chemicals; Rashtriya Chemicals and Fertilizers | RCOM: RCom; Reliance Communication
RECLTD: Rural Electrification Corporation; Rural Electrification Corp; REC Ltd; REC Limited | RELIANCE: Reliance Industries; RIL; Reliance Jio; Reliance Retail | RELINFRA: Reliance Infra | RVNL: RVNL; Rail Vikas | SAIL: Steel Authority of India; Steel Authority
SBICARD: SBI Cards; SBI Card | SBILIFE: SBI Life; SBI Life Insurance | SBIN: State Bank of India | SAMMAANCAP: Indiabulls Housing; Indiabulls Housing Finance | SHRIRAMFIN: Shriram Transport; Shriram Transport Finance | SUNPHARMA: Sun Pharma; Sun Pharmaceutical; Sun Pharmaceuticals | SUNTV: Sun TV
SUZLON: Suzlon | TATACOMM: Tata Comm | TATACONSUM: Tata Consumer; Tata Global Beverages; Tata Global | TATAPOWER: Tata Power | TATASTLBSL: Bhushan Steel | TCS: TCS; Tata Consultancy; Tata Consultancy Services | TITAN: Titan Company; Titan Co
TIINDIA: Tube Investments | TORNTPHARM: Torrent Pharma | TV18BRDCST: TV18 | TVSMOTOR: TVS Motor; TVS Motors; TVS Motor Co | UBL: United Breweries | ULTRACEMCO: UltraTech; Ultratech Cement | UNITDSPR: United Spirits | UPL: UPL Ltd; UPL Limited; United Phosphorus
VEDL: Vedanta Ltd; Vedanta Limited; Sesa Sterlite | VBL: Varun Beverages | WHIRLPOOL: Whirlpool India | YESBANK: Yes Bank | ZEEL: Zee Entertainment | ZYDUSLIFE: Cadila Healthcare; Zydus Cadila; Zydus Life | AWL: Adani Wilmar | GROWW: Groww | DELHIVERY: Delhivery | LENSKART: Lenskart
JETAIRWAYS: Jet Airways | VIDEOIND: Videocon | UNITECH: Unitech | GITANJALI: Gitanjali Gems | FRETAIL: Future Retail | PHOENIXLTD: Phoenix Mills | HAVELLS: Havells | BHARATFORG: Bharat Forge | GLENMARK: Glenmark; Glenmark Pharma
CADILAHC: Cadila Healthcare | COFORGE: NIIT Tech; NIIT Technologies | PERSISTENT: Persistent Systems | TATATECH: Tata Tech | TATACHEM: Tata Chem | KAYNES: Kaynes Tech; Kaynes Technology | POLYCAB: Polycab | WAAREEENER: Waaree | INOXWIND: Inox Wind
SONACOMS: Sona BLW; Sona Comstar | PATANJALI: Patanjali Foods; Ruchi Soya | MANYAVAR: Vedant Fashions; Manyavar | FIRSTCRY: FirstCry; Brainbees | HONASA: Honasa; Mamaearth | PWL: Physics Wallah; PhysicsWallah | SWIGGY: Swiggy | MEESHO: Meesho
APLAPOLLO: APL Apollo | CDSL: CDSL; Central Depository Services | CAMS: Computer Age Management | IEX: Indian Energy Exchange | JSL: Jindal Stainless | NSLNISP: NMDC Steel | GVT&D: GE T&D India; GE Vernova T&D | POWERINDIA: Hitachi Energy India; ABB Power Products
ENRIN: Siemens Energy India | TATAELXSI: Tata Elxsi | HEXT: Hexaware | PIIND: PI Industries | BALKRISIND: Balkrishna Industries | ESCORTS: Escorts Kubota; Escorts Ltd | COALINDIA: Coal India | FEDERALBNK: Federal Bank Ltd | BANDHANBNK: Bandhan Bank
AUBANK: AU Small Finance; AU Small Finance Bank | RBLBANK: RBL Bank; Ratnakar Bank | INDUSINDBK: IndusInd | SREINFRA: Srei Infra | JPPOWER: JP Power; Jaiprakash Power | ADANIENSOL: Adani Energy | ADANIGREEN: Adani Green
BIOCON: Biocon | CIPLA: Cipla | INFY: Infosys | WIPRO: Wipro | DLF: DLF | NTPC: NTPC | NMDC: NMDC | NHPC: NHPC | SJVN: SJVN | MMTC: MMTC | BEML: BEML | CEATLTD: CEAT; Ceat Tyres | CESC: CESC | COFFEEDAY: Coffee Day; Cafe Coffee Day | EMAMILTD: Emami | VAKRANGEE: Vakrangee
JUSTDIAL: Justdial; Just Dial | THERMAX: Thermax | VOLTAS: Voltas | SPICEJET: SpiceJet | WOCKPHARMA: Wockhardt | SOBHA: Sobha Ltd; Sobha Developers | DABUR: Dabur | GAIL: GAIL India; GAIL (India) | POWERGRID: PGCIL | ZYDUSLIFE: Zydus | CHOLAFIN: Cholamandalam | ARE&M: Amara Raja; Amara Raja Batteries | MOTHERSON: Motherson | BERGEPAINT: Berger Paints | SHREECEM: Shree Cements | GRASIM: Grasim | LTM: LTI Mindtree
MEDANTA: Medanta | KPIL: Kalpataru Power; Kalpataru Projects | AJANTPHARM: Ajanta Pharma | JKTYRE: JK Tyre | JKCEMENT: JK Cement | TMPV: Tata Motors PV; Jaguar Land Rover | EICHERMOT: Royal Enfield | RELINFRA: RInfra | JPASSOCIAT: Jaypee Group | APLLTD: Alembic Pharma | PRESTIGE: Prestige Estates
TITAGARH: Titagarh Wagons | SYNGENE: Syngene | ALKEM: Alkem | BLS: BLS International | ABFRL: Aditya Birla Fashion | STAR: Strides Pharma; Strides Shasun; Strides Arcolab | NETWORK18: Network18
"""
LOCAL = """
BEL: BEL | GAIL: GAIL | ICICIBANK: ICICI Bank | INDIGO: IndiGo | ITC: ITC | LICI: LIC | PNB: PNB | SBIN: SBI | HAL: HAL | PFC: PFC | IDBI: IDBI | IDFC: IDFC | FEDERALBNK: Federal Bank | UNIONBANK: Union Bank | INDIANB: Indian Bank | CORPBANK: Corporation Bank
CENTRALBK: Central Bank of India | MRF: MRF | LUPIN: Lupin | NDTV: NDTV | HFCL: HFCL | CRISIL: Crisil | ICRA: ICRA | HMT: HMT | PVRINOX: PVR | UPL: UPL | SRF: SRF | IFCI: IFCI | ITDC: ITDC | MTNL: MTNL | BANKBARODA: Bank of Baroda | VEDL: Vedanta | RELIANCE: Jio | INFY: Infy | TECHM: TechM; Tech M | JIOFIN: JFSL | COALINDIA: CIL | AUBANK: AU Bank | ICICILIFE: ICICI Pru | TMPV: JLR | MAXHEALTH: Max Hospital | EXIDEIND: Exide | M&M: M&M | GODREJPROP: Godrej Properties | AMBUJACEM: Ambuja
ACC: ACC Cement; ACC Cements | HINDZINC: Hindustan Zinc | DISHTV: Dish TV | IRB: IRB | BRITANNIA: Britannia | COLPAL: Colgate | CASTROLIND: Castrol | VBL: Varun Beverage | SCI: Shipping Corporation; Shipping Corp | LAKSHVILAS: LVB | EDELWEISS: Edelweiss
"""
WEAK = """ACC Gati Advanta HSIL Alembic Arvind Astral Atul Bosch BSE CARE CMC Cupid EIH Epigral EPL Eternal FDC Geometric HEG H.E.G. ITI KCP KSB LTM Mercator MOIL Nava NCC NIIT Pfizer Raymond REC RITES SIS
Siemens Symphony Trent Trident Titan Abbott ABB BASF Sanofi Gillette Linde Timken Whirlpool Honeywell Hyundai 3M SKF Bata Escorts Campus Indigo IEX MCX IOC FACT MGL IGL Trident DCW Affle Hikal Castrol Page Max Federal Nestle Colgate Redington Westlife Sagility Suzlon Reliance Fortis Zee Kotak BoB Dixon HCL Persistent Idea LTI Indiabulls SAIL Sobha""".split() + ["Oil India", "Power Grid", "Global Health", "Black Box", "Thomas Cook", "Thomas Cook India",
        "Indian Hotels", "Financial Technologies", "Data Patterns", "Data Patterns India", "Financial Technologies India"]
WEAK_FOR = {"Titan": "TITAN", "Abbott": "ABBOTINDIA", "ABB": "ABB", "BASF": "BASF", "Sanofi": "SANOFI", "Gillette": "GILLETTE", "Linde": "LINDEINDIA", "Timken": "TIMKEN",
            "Whirlpool": "WHIRLPOOL", "Honeywell": "HONAUT", "Hyundai": "HYUNDAI", "3M": "3MINDIA", "SKF": "SKFINDIA", "Bata": "BATAINDIA", "Escorts": "ESCORTS", "IEX": "IEX", "MCX": "MCX",
            "IOC": "IOC", "FACT": "FACT", "MGL": "MGL", "IGL": "IGL", "Max": None, "Page": None, "Federal": None, "Nestle": "NESTLEIND", "Indigo": None, "Colgate": None, "Castrol": None, "Campus": None, "Reliance": "RELIANCE", "Fortis": "FORTIS", "Zee": "ZEEL", "Kotak": "KOTAKBANK", "BoB": "BANKBARODA", "Dixon": "DIXON", "HCL": "HCLTECH", "Persistent": "PERSISTENT",
            "Idea": "IDEA", "LTI": "LTM", "Indiabulls": "SAMMAANCAP", "SAIL": "SAIL", "Sobha": "SOBHA", "Oil India": "OIL", "Power Grid": "POWERGRID", "Indian Hotels": "INDHOTEL"}
NOT = """RRB NTPC; Infosys Prize; Infy Prize; Infosys Foundation; Infosys Science Foundation; Exide Life; Exide Life Insurance; Jio MAMI; Jio Effect; Stock Idea; Stock Ideas; Stocks Idea; Share Idea; Trading Idea; Trading Ideas; Investment Idea; HDFC Mutual Fund; HDFC MF; HDFC Ergo; HDFC Securities; HDFC Capital; HDFC Credila; HDFC Pension; HDFC Sky; ICICI Direct; ICICI Prudential Mutual Fund; ICICI Prudential MF; ICICI Prudential AMC; ICICI Ventures; ICICI Venture
SBI Mutual Fund; SBI MF; SBI Capital Markets; SBI Caps; SBI Funds; SBI Research; SBI Securities; SBI General Insurance; Kotak Securities; Kotak Institutional Equities; Kotak Mutual Fund; Kotak Institutional; Kotak Mahindra Asset Management; Kotak Mahindra Mutual Fund; Kotak AMC
Axis Mutual Fund; Axis Securities; Axis Capital; Axis MF; Reserve Bank of India; Exim Bank of India; Export Import Bank of India; Small Industries Development Bank of India; Bajaj Allianz; Bajaj Electric; Tata Sons; Tata Group; Tata Trusts; Tata Mutual Fund; Tata AIA; Tata AIG; Tata Steel Europe; Tata Realty; Tata Memorial; Tata Projects
Tata Motors Finance; Aditya Birla Group; Aditya Birla Sun Life Mutual Fund; Reliance Securities; Reliance Mutual Fund; Reliance Group; Reliance General Insurance; Reliance Foundation; Reliance Defence; LIC Mutual Fund; LIC MF; L&T Mutual Fund; L&T Metro; L&T Realty; Airtel Africa; Airtel Payments Bank; Bharti AXA; Bharti Enterprises
Mahindra Group; Mahindra University; Kotak Mahindra Life; Indian Oil Tanking; JSW Group; JSW Sports; JSW Paints; Jindal Global; Jindal Global University; Godrej Group; Godrej & Boyce; Godrej Boyce; Siemens Healthineers; Siemens AG; Siemens Gamesa; Hyundai Motor Group; Hyundai Motor Company
ABB Ltd Switzerland; Abbott Laboratories; Nestle SA; Union Bank of Switzerland; Indian Bank Association; Indian Banks Association; Federal Bank of New York; Federal Reserve Bank; Vedanta Resources; Motilal Oswal Mutual Fund; Edelweiss Mutual Fund; Edelweiss Tokio; Muthoot Fincorp; Muthoot Microfin; Muthoot Capital; Shriram Group
Shriram Life; Max Bupa; Max Life; Max Life Insurance; Fortis Hospital Mohali; Apollo Global Management; Apollo Global; Apollo Pharmacy; Adani Group; Adani Foundation; NDTV Profit; NDTV Gadgets; PNB MetLife; PNB Gilts; Canara Robeco; Canara HSBC; BoB Capital; Bank of Baroda Cricket; Union Bank of the Philippines; UTI Mutual Fund; UTI MF; NSE BSE; BSE Sensex; BSE Midcap; BSE Smallcap; ITI Mutual Fund
Yes Securities; IDBI Capital; IDBI Federal; IDFC Mutual Fund; IDFC MF; IDFC Securities; DSP BlackRock; Emkay; Nippon India Mutual Fund; Hero Electric; Hero Cycles; Hero Fincorp; Hero Future Energies; Hero Enterprise; Maruti Udyog; Maruti Rao; Maruti Raos; TVS Credit; TVS Group; Ola Cabs; Future Group; Zee News; Zee Media; Zee Business; Zee TV; Sri Aurobindo; Aurobindo Ghosh; Aurobindo Ghose; TCS on; TCS rate; TDS TCS; TDS and TCS; TCS New York City Marathon; TCS London Marathon; TCS World 10K; TCS Marathon; Indian oil demand; Indian oil imports; Indian oil companies; Indian oil refiners
Indian oil firms; India cement demand; BSE Odisha; BSE Telangana; CNBC TV18; Health care; DLF Phase; International Coffee Day; Wockhardt Hospital; Wockhardt Hospitals; Videocon d2h; Set sail; Sobha Surendran; Zee5; Zee Studios; Zee Cinema; Advaita Vedanta; Vedanta Society; Ramakrishna Vedanta; Vedanta Philosophy; Self Reliance; Reliance Fresh; Sun TV News; ACC Women; ACC Emerging""".replace("\n", ";")
PARENT_NAME = {"colgate palmolive"}     # also the full name of the foreign parent, so it counts only on a listed Indian website
# names that moved from one stock to another: (name, stock_id, from, until)
DATED = [("HDFC", "HDFC", None, "2023-06-30"), ("HDFC", "HDFCBANK", "2023-07-01", None), ("Siemens Energy", "ENRIN", "2025-06-01", None), ("Siemens Energy", None, None, "2025-05-31"),
         ("Equitas", "EQUITAS", None, "2023-01-31"), ("Equitas", "EQUITASBNK", "2023-02-01", None), ("Ujjivan", "UJJIVAN", None, "2024-04-30"), ("Ujjivan", "UJJIVANSFB", "2024-05-01", None),
         ("Tata Motors", "TMPV", None, "2025-10-31"), ("Tata Motors", "TMCV", "2025-11-01", None), ("Tata Motors Commercial Vehicles", "TMCV", None, None),
         ("KPIT Technologies", "BSOFT", None, "2019-01-31"), ("KPIT", "BSOFT", None, "2019-01-31"), ("KPIT Technologies", "KPITTECH", "2019-02-01", None), ("KPIT", "KPITTECH", "2019-02-01", None),
         ("Max India", "MFSL", None, "2016-01-31"), ("Max India", "MAXINDIA", "2016-02-01", None),
         ("Tube Investments of India", "CHOLAHLDNG", None, "2017-08-31"), ("Tube Investments", "CHOLAHLDNG", None, "2017-08-31"),
         ("Tube Investments of India", "TIINDIA", "2017-09-01", None), ("Tube Investments", "TIINDIA", "2017-09-01", None),
         ("Gujarat Fluorochemicals", "GFLLIMITED", None, "2019-07-31"), ("Gujarat Fluorochemicals", "FLUOROCHEM", "2019-08-01", None),
         ("HEG", "HEGAM", None, "2026-10-31"), ("HEG", "HEGRAPHITE", "2026-11-01", None),
         ("Crompton Greaves", "CGPOWER", None, "2017-03-31"), ("Crompton Greaves", "CROMPTON", "2017-04-01", None),
         ("Dalmia Bharat", "DALMIABHA", None, "2018-12-31"), ("Dalmia Bharat", "DALBHARAT", "2019-01-01", None),
         ("Future Retail", "FEL", None, "2016-05-31"), ("Future Retail", "FRETAIL", "2016-06-01", None),
         ("Hexaware Technologies", "HEXAWARE", None, "2020-11-30"), ("Hexaware", "HEXAWARE", None, "2020-11-30"), ("Hexaware Technologies", "HEXT", "2025-01-01", None), ("Hexaware", "HEXT", "2025-01-01", None),
         ("Techno Electric & Engineering", "TECHNO", None, "2018-08-31"), ("Techno Electric & Engineering", "TECHNOE", "2018-09-01", None),
         ("Techno Electric & Engineering Company", "TECHNO", None, "2018-08-31"), ("Techno Electric & Engineering Company", "TECHNOE", "2018-09-01", None)]


def clean(name: str) -> str:
    if normalise(name) in ("ltd", "limited", ""):
        return ""
    name = re.sub(r"\s+", " ", name.replace("*", "").replace("#", "")).strip()
    while re.search(r"(?i)[\s,]+\(?(limited|ltd)\b\.?\)?\s*$", name):
        name = re.sub(r"(?i)[\s,]+\(?(limited|ltd)\b\.?\)?\s*$", "", name)
    return name.strip(" ,/")


def parse(block: str) -> list[tuple[str, str]]:
    out = []
    for part in block.replace("\n", "|").split("|"):
        if part.strip():
            sid, names = part.split(":", 1)
            out += [(sid.strip(), n.strip()) for n in names.split(";") if n.strip()]
    return out


def main() -> None:
    spells = pd.read_csv(REF / "nifty500_membership.csv", parse_dates=["start", "end"])
    ids = sorted(spells.loc[spells["end"].isna() | (spells["end"] > "2015-03-01"), "stock_id"].unique())
    names = {i: [] for i in ids}
    for r in pd.read_csv(REF / "nifty500_events.csv").itertuples():
        if r.symbol in names and "inferred" not in str(r.note) and "notice" not in str(r.note):
            names[r.symbol].append(clean(str(r.note)))
    for r in pd.read_csv(REF / "nifty500_constituents_2026-12-04.csv").itertuples():
        if r.Symbol in names:
            names[r.Symbol].append(clean(r[1]))
    names.update({k: v for k, v in FIX.items() if k in names})
    dated = {(normalise(n), s) for n, s, _, _ in DATED}
    moved = {normalise(n) for n, *_ in DATED}
    weak = {normalise(w) for w in WEAK}
    rows = {}

    def add(name, sid, rule, how, start=None, until=None):
        key = normalise(name)
        if not key or (sid is not None and sid not in names):
            return
        if start is None and until is None and key in moved:
            return                       # names with dates are added from DATED only
        rows.setdefault((key, sid, start or ""), {"stock_id": sid or "", "name": name, "match": key, "rule": rule, "source": how,
                                                  "from": start or "", "until": until or ""})
    for sid, name in parse(LOCAL):
        add(name, sid, "local", "short form")
    for sid, name in parse(ANYWHERE):
        add(name, sid, "anywhere", "short form")
    for w, sid in WEAK_FOR.items():
        if sid:
            add(w, sid, "weak", "short form")
    for name, sid, start, until in DATED:
        rule = "not" if sid is None else "weak" if normalise(name) in weak else "local" if name in ("HDFC", "Siemens Energy") else "anywhere"
        rows[(normalise(name), sid, start or "")] = {"stock_id": sid or "", "name": name, "match": normalise(name), "rule": rule, "source": "dated", "from": start or "", "until": until or ""}
    for sid, ns in names.items():
        for n in ns:
            for v in sorted({n, re.sub(r"(?i)\s*\((india|i)\)$", "", n), re.sub(r"(?i)\s*\((india|i)\)$", " India", n), re.sub(r"(?i)\s+(company|co\.?|corporation)$", "", n)}):
                key = normalise(v)
                one = len(key.split()) == 1
                if v != n and one and "(" not in n:
                    continue             # 'Birla Corporation' must not become 'Birla'
                add(v, sid, "weak" if key in weak or (one and len(key) <= 3) else "local" if one or key in PARENT_NAME else "anywhere", "full name")
    for n in NOT.split(";"):
        if n.strip():
            rows[(normalise(n), None, "")] = {"stock_id": "", "name": n.strip(), "match": normalise(n), "rule": "not", "source": "blocked", "from": "", "until": ""}
    df = pd.DataFrame(rows.values()).sort_values(["stock_id", "source", "name"]).reset_index(drop=True)
    blocked = set(df.loc[(df["rule"] == "not") & (df["source"] == "blocked"), "match"])
    clash = df[(df["rule"] != "not") & df["match"].isin(blocked)]
    assert clash.empty, clash
    for m, g in df[df["rule"] != "not"].groupby("match"):
        if g["stock_id"].nunique() > 1 and not (g["source"] == "dated").all():
            print("SHARED NAME:", m, list(g["stock_id"]))
    missing = [i for i in ids if i not in set(df["stock_id"])]
    print(len(df), "names for", df["stock_id"].nunique() - 1, "stocks; without a name:", missing)
    print(df["rule"].value_counts().to_dict())
    df.to_csv(ROOT / "reference/company_names.csv", index=False)


if __name__ == "__main__":
    main()
