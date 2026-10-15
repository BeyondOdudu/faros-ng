"""Nigerian regulatory context (dated). Shown as context only: never modelled as a cost, penalty or credit.

Author: Oduduabasi Uwah (FAROS-NG)
"""
AS_OF = "2026-10-15"

CONTEXT = [
    {
        "date": "2022-11",
        "instrument": "NUPRC Guidelines for Management of Fugitive Methane and Greenhouse Gases Emissions in the "
                      "Upstream Oil and Gas Operations in Nigeria",
        "relevance": "GHG management plans, quarterly monitoring and reporting, methane quantification systems, LDAR.",
        "source": "https://www.iea.org/policies/16952-guidelines-for-management-of-fugitive-methane-and-greenhouse-"
                  "gases-emissions-in-the-upstream-oil-and-gas-operations-in-nigeria",
    },
    {
        "date": "2023",
        "instrument": "Gas Flaring, Venting and Methane Emissions (Prevention of Waste and Pollution) Regulations, 2023",
        "relevance": "Producers keep daily records of gas flaring, venting and fugitive methane emissions.",
        "source": "https://www.iea.org/policies/29172-gas-flaring-venting-and-methane-emissions-prevention-of-waste-"
                  "and-pollution-regulations-2023",
    },
    {
        "date": "2026-04-11",
        "instrument": "NUPRC Directive on implementing standardized templates and transitioning to measurement-based "
                      "methane and GHG reporting",
        "relevance": "At minimum IPCC Tier 2 reporting from Q3 2026; full transition to Tier 3 (measurement-based "
                     "MRV) by January 2027. OGMP 2.0, API, ISO and IPCC frameworks accepted.",
        "source": "https://www.nuprc.gov.ng/media/news/b3f0614395dd79cd01ae509f",
    },
]

NOTE = ("Dated context only, as understood on " + AS_OF + ". FAROS never models regulatory cost, penalties or "
        "credits. Check the primary NUPRC documents before relying on any date or requirement.")
