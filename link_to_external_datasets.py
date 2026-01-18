from rdflib import Graph, Namespace, URIRef
from rdflib.namespace import OWL
import csv

MED = Namespace("http://www.semanticweb.org/medicines/ontology#")
DBPEDIA = Namespace("http://dbpedia.org/resource/")
WIKIDATA = Namespace("http://www.wikidata.org/entity/")

# Load existing RDF
g = Graph()
g.parse("medicines_data.ttl", format="turtle")

# Mapping dictionary (you'll expand this)
dbpedia_links = {
    "Cipla Ltd": DBPEDIA["Cipla"],
    "Lupin Ltd": DBPEDIA["Lupin_Pharmaceuticals"],
    "Acne": DBPEDIA["Acne"],
    "India": DBPEDIA["India"],
    "Adapalene": DBPEDIA["Adapalene"],
    "Clindamycin": DBPEDIA["Clindamycin"],
    "Dapsone": DBPEDIA["Dapsone"],
}

wikidata_links = {
    "Cipla Ltd": WIKIDATA["Q1092294"],
    "Lupin Ltd": WIKIDATA["Q6705000"],
    "Acne": WIKIDATA["Q171497"],
    "India": WIKIDATA["Q668"],
    "Adapalene": WIKIDATA["Q2823300"],
    "Clindamycin": WIKIDATA["Q272788"],
    "Dapsone": WIKIDATA["Q407241"],
}

# Add links
for med_uri, med_name in g.subject_objects(MED.medName):
    # Link manufacturers
    for mfg_uri in g.objects(med_uri, MED.manufacturedBy):
        mfg_name = str(g.value(mfg_uri, MED.manufacturerName))
        if mfg_name in dbpedia_links:
            g.add((mfg_uri, OWL.sameAs, dbpedia_links[mfg_name]))
        if mfg_name in wikidata_links:
            g.add((mfg_uri, OWL.sameAs, wikidata_links[mfg_name]))

# Link diseases
for disease_uri, disease_name in g.subject_objects(MED.diseaseName):
    disease_str = str(disease_name)
    if disease_str in dbpedia_links:
        g.add((disease_uri, OWL.sameAs, dbpedia_links[disease_str]))
    if disease_str in wikidata_links:
        g.add((disease_uri, OWL.sameAs, wikidata_links[disease_str]))

# Save linked data
g.serialize("medicines_data_linked.ttl", format="turtle")
print("Linking complete! External links added.")