from rdflib import Graph, Namespace, Literal, URIRef
from rdflib.namespace import RDF, RDFS, OWL, XSD
import csv
import urllib.parse

# Define namespaces
MED = Namespace("http://www.semanticweb.org/medicines/ontology#")
SCHEMA = Namespace("http://schema.org/")
DBO = Namespace("http://dbpedia.org/ontology/")

# Create RDF graph
g = Graph()

# Bind namespaces
g.bind("med", MED)
g.bind("schema", SCHEMA)
g.bind("dbo", DBO)
g.bind("rdfs", RDFS)
g.bind("owl", OWL)

def create_uri_safe(text):
    """Convert text to URI-safe format"""
    if not text:
        return "unknown"
    # Remove special characters, replace spaces with underscores
    safe = urllib.parse.quote(str(text).strip().replace(" ", "_").replace("/", "_"), safe="")
    return safe

def convert_csv_to_rdf(csv_file, output_file, limit=None):
    """
    Convert medicines.csv to RDF format
    limit: Number of rows to process (None for all)
    """
    with open(csv_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        count = 0
        
        for row in reader:
            if limit and count >= limit:
                break
                
            # Extract data from CSV row
            disease_name = row.get('disease_name', '').strip()
            med_name = row.get('med_name', '').strip()
            manufacturer = row.get('drug_manufacturer', '').strip()
            generic_name = row.get('generic_name', '').strip()
            final_price = row.get('final_price', '').strip()
            mrp = row.get('price', '').strip()
            prescription = row.get('prescription_required', '').strip()
            country = row.get('drug_manufacturer_origin', '').strip()
            med_url = row.get('med_url', '').strip()
            disease_url = row.get('disease_url', '').strip()
            
            # Skip empty rows
            if not med_name:
                continue
            
            # Create URIs
            med_uri = MED[create_uri_safe(med_name)]
            disease_uri = MED[create_uri_safe(disease_name.split('(')[0].strip())]
            manufacturer_uri = MED[create_uri_safe(manufacturer.replace('* Mkt: ', '').replace('*', '').strip())]
            country_uri = MED[create_uri_safe(country.replace('* Country of Origin: ', '').strip())]
            generic_name_uri = MED[create_uri_safe(generic_name)]
            
            # Create Medicine instance
            g.add((med_uri, RDF.type, MED.Medicine))
            g.add((med_uri, MED.medName, Literal(med_name, datatype=XSD.string)))
            
            if med_url:
                g.add((med_uri, MED.medURL, URIRef(med_url)))
            
            # Link to Disease
            if disease_name:
                disease_clean = disease_name.split('(')[0].strip()
                g.add((disease_uri, RDF.type, MED.Disease))
                g.add((disease_uri, MED.diseaseName, Literal(disease_clean, datatype=XSD.string)))
                g.add((med_uri, MED.treats, disease_uri))
                g.add((disease_uri, MED.treatedBy, med_uri))
            
            # Link to Manufacturer
            if manufacturer:
                mfg_clean = manufacturer.replace('* Mkt: ', '').replace('*', '').strip()
                if mfg_clean:
                    g.add((manufacturer_uri, RDF.type, MED.Manufacturer))
                    g.add((manufacturer_uri, MED.manufacturerName, Literal(mfg_clean, datatype=XSD.string)))
                    g.add((med_uri, MED.manufacturedBy, manufacturer_uri))
                    g.add((manufacturer_uri, MED.produces, med_uri))
            
            # Link to Country
            if country:
                country_clean = country.replace('* Country of Origin: ', '').strip()
                if country_clean:
                    g.add((country_uri, RDF.type, MED.Country))
                    g.add((country_uri, MED.countryName, Literal(country_clean, datatype=XSD.string)))
                    if manufacturer:
                        g.add((manufacturer_uri, MED.locatedIn, country_uri))
            
            # Add Generic Name
            if generic_name:
                g.add((generic_name_uri, RDF.type, MED.GenericName))
                g.add((generic_name_uri, MED.genericNameText, Literal(generic_name, datatype=XSD.string)))
                g.add((med_uri, MED.hasGenericName, generic_name_uri))
            
            # Add Price
            if final_price:
                try:
                    # Extract numeric value from price string (e.g., "₹409.33" -> 409.33)
                    price_value = float(final_price.replace('₹', '').replace(',', '').strip())
                    price_uri = MED[f"Price_{create_uri_safe(med_name)}"]
                    g.add((price_uri, RDF.type, MED.Price))
                    g.add((price_uri, MED.finalPrice, Literal(price_value, datatype=XSD.decimal)))
                    g.add((price_uri, MED.currency, Literal("INR", datatype=XSD.string)))
                    g.add((med_uri, MED.hasPrice, price_uri))
                except:
                    pass
            
            # Add Prescription Requirement
            if prescription:
                if "Rx required" in prescription or "Rx" in prescription:
                    g.add((med_uri, MED.requiresPrescriptionProp, MED.Rx_Required))
            
            # Extract Dosage Form from med_name (simple heuristic)
            dosage_form = None
            if "Gel" in med_name:
                dosage_form = MED.Gel
            elif "Tablet" in med_name:
                dosage_form = MED.Tablet
            elif "Capsule" in med_name:
                dosage_form = MED.Capsule
            elif "Injection" in med_name:
                dosage_form = MED.Injection
            elif "Cream" in med_name:
                dosage_form = MED.Cream
            
            if dosage_form:
                g.add((med_uri, MED.hasDosageForm, dosage_form))
            
            count += 1
            if count % 1000 == 0:
                print(f"Processed {count} records...")
    
    # Serialize to Turtle format
    g.serialize(destination=output_file, format='turtle')
    print(f"\nConversion complete! {count} records converted.")
    print(f"Output saved to: {output_file}")
    return count

# Run conversion
if __name__ == "__main__":
    # Convert first 1000 records for testing (remove limit for full conversion)
    convert_csv_to_rdf('medicines.csv', 'medicines_data.ttl', limit=None)
    