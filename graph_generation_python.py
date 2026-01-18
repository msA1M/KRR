#!/usr/bin/env python3
"""
Graph Generation using Python
This script generates the RDF graph from CSV and provides graph statistics
"""

from rdflib import Graph, Namespace, RDF, RDFS, OWL, Literal, URIRef
from rdflib.namespace import XSD
import csv
import urllib.parse
from collections import Counter, defaultdict
from datetime import datetime

# Define namespaces
MED = Namespace("http://www.semanticweb.org/medicines/ontology#")
SCHEMA = Namespace("http://schema.org/")
DBO = Namespace("http://dbpedia.org/ontology#")

print("=" * 70)
print("GRAPH GENERATION USING PYTHON")
print("=" * 70)

# ============================================
# UTILITY FUNCTIONS
# ============================================

def create_uri_safe(text):
    """Convert text to URI-safe format"""
    if not text:
        return "unknown"
    safe = urllib.parse.quote(str(text).strip().replace(" ", "_").replace("/", "_"), safe="")
    return safe

def create_uri(entity_type, name):
    """Create a URI for an entity"""
    safe_name = create_uri_safe(name)
    return MED[safe_name]

# ============================================
# GRAPH GENERATION
# ============================================

def generate_graph_from_csv(csv_file, limit=None):
    """
    Generate RDF graph from CSV file
    Returns: RDF Graph object
    """
    print(f"\n1. Generating graph from {csv_file}...")
    
    g = Graph()
    
    # Bind namespaces
    g.bind("med", MED)
    g.bind("schema", SCHEMA)
    g.bind("dbo", DBO)
    g.bind("rdfs", RDFS)
    g.bind("owl", OWL)
    
    stats = {
        'medicines': 0,
        'diseases': 0,
        'manufacturers': 0,
        'ingredients': 0,
        'triples': 0
    }
    
    with open(csv_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        count = 0
        
        for row in reader:
            if limit and count >= limit:
                break
            
            # Extract data
            disease_name = row.get('disease_name', '').strip()
            med_name = row.get('med_name', '').strip()
            manufacturer = row.get('drug_manufacturer', '').strip()
            generic_name = row.get('generic_name', '').strip()
            final_price = row.get('final_price', '').strip()
            mrp = row.get('price', '').strip()
            prescription = row.get('prescription_required', '').strip()
            country = row.get('drug_manufacturer_origin', '').strip()
            dosage_form = row.get('drug_varient', '').strip()
            ingredients = row.get('drug_content', '').strip()
            
            if not med_name:
                continue
            
            # Create URIs
            med_uri = create_uri("Medicine", med_name)
            disease_uri = create_uri("Disease", disease_name)
            mfg_uri = create_uri("Manufacturer", manufacturer) if manufacturer else None
            country_uri = create_uri("Country", country) if country else None
            price_uri = MED[f"{create_uri_safe(med_name)}_Price"]
            presc_req_uri = MED[f"{create_uri_safe(med_name)}_PrescriptionReq"]
            
            # Medicine type
            g.add((med_uri, RDF.type, MED.Medicine))
            stats['medicines'] += 1
            stats['triples'] += 1
            
            # Medicine name
            if med_name:
                g.add((med_uri, MED.medName, Literal(med_name, datatype=XSD.string)))
                stats['triples'] += 1
            
            # Disease
            if disease_name:
                g.add((disease_uri, RDF.type, MED.Disease))
                g.add((disease_uri, MED.diseaseName, Literal(disease_name, datatype=XSD.string)))
                g.add((med_uri, MED.treats, disease_uri))
                stats['diseases'] = max(stats['diseases'], len(set([disease_name])))
                stats['triples'] += 3
            
            # Manufacturer
            if manufacturer and mfg_uri:
                g.add((mfg_uri, RDF.type, MED.Manufacturer))
                g.add((mfg_uri, MED.manufacturerName, Literal(manufacturer, datatype=XSD.string)))
                g.add((med_uri, MED.manufacturedBy, mfg_uri))
                if country and country_uri:
                    g.add((country_uri, RDF.type, MED.Country))
                    g.add((mfg_uri, MED.locatedIn, country_uri))
                    stats['triples'] += 2
                stats['manufacturers'] = max(stats['manufacturers'], len(set([manufacturer])))
                stats['triples'] += 3
            
            # Price
            if final_price:
                try:
                    price_value = float(final_price)
                    g.add((price_uri, RDF.type, MED.Price))
                    g.add((price_uri, MED.finalPrice, Literal(price_value, datatype=XSD.decimal)))
                    g.add((med_uri, MED.hasPrice, price_uri))
                    if mrp:
                        try:
                            mrp_value = float(mrp)
                            g.add((price_uri, MED.mrp, Literal(mrp_value, datatype=XSD.decimal)))
                            stats['triples'] += 1
                        except:
                            pass
                    stats['triples'] += 3
                except:
                    pass
            
            # Prescription requirement
            if prescription:
                g.add((presc_req_uri, RDF.type, MED.PrescriptionRequirement))
                presc_bool = prescription.lower() in ['true', 'yes', '1']
                g.add((presc_req_uri, MED.requiresPrescriptionProp, Literal(presc_bool, datatype=XSD.boolean)))
                g.add((med_uri, MED.hasPrescriptionRequirement, presc_req_uri))
                stats['triples'] += 3
            
            # Dosage form
            if dosage_form:
                dosage_uri = MED[create_uri_safe(dosage_form)]
                g.add((med_uri, MED.hasDosageForm, dosage_uri))
                stats['triples'] += 1
            
            # Ingredients
            if ingredients:
                ingredient_list = [i.strip() for i in ingredients.split(',') if i.strip()]
                for ingredient_name in ingredient_list:
                    ingredient_uri = create_uri("ActiveIngredient", ingredient_name)
                    g.add((ingredient_uri, RDF.type, MED.ActiveIngredient))
                    g.add((ingredient_uri, MED.ingredientName, Literal(ingredient_name, datatype=XSD.string)))
                    g.add((med_uri, MED.hasActiveIngredient, ingredient_uri))
                    stats['ingredients'] = max(stats['ingredients'], len(set(ingredient_list)))
                    stats['triples'] += 3
            
            count += 1
            if count % 1000 == 0:
                print(f"   Processed {count:,} records...")
    
    print(f"   ✓ Generated graph with {stats['triples']:,} triples")
    print(f"   • Medicines: {stats['medicines']:,}")
    print(f"   • Diseases: {stats['diseases']:,}")
    print(f"   • Manufacturers: {stats['manufacturers']:,}")
    print(f"   • Ingredients: {stats['ingredients']:,}")
    
    return g, stats

# ============================================
# GRAPH STATISTICS
# ============================================

def analyze_graph(g):
    """Analyze the generated graph and provide statistics"""
    print("\n2. Analyzing Generated Graph...")
    print("-" * 70)
    
    stats = {
        'total_triples': len(g),
        'medicines': set(),
        'diseases': set(),
        'manufacturers': set(),
        'ingredients': set(),
        'properties_used': Counter(),
        'relationships': Counter()
    }
    
    # Count entities
    for s, p, o in g:
        # Count medicines
        if (s, RDF.type, MED.Medicine) in g:
            stats['medicines'].add(s)
        
        # Count diseases
        if (s, RDF.type, MED.Disease) in g:
            stats['diseases'].add(s)
        
        # Count manufacturers
        if (s, RDF.type, MED.Manufacturer) in g:
            stats['manufacturers'].add(s)
        
        # Count ingredients
        if (s, RDF.type, MED.ActiveIngredient) in g:
            stats['ingredients'].add(s)
        
        # Count property usage
        if str(p).startswith(str(MED)):
            prop_name = str(p).split('#')[-1]
            stats['properties_used'][prop_name] += 1
        
        # Count relationships
        if p == MED.treats:
            stats['relationships']['treats'] += 1
        elif p == MED.manufacturedBy:
            stats['relationships']['manufacturedBy'] += 1
        elif p == MED.hasActiveIngredient:
            stats['relationships']['hasActiveIngredient'] += 1
    
    return stats

def print_statistics(stats):
    """Print graph statistics"""
    print("\n3. Graph Statistics:")
    print("=" * 70)
    
    print(f"\n   Total Triples: {stats['total_triples']:,}")
    print(f"\n   Entities:")
    print(f"   • Medicines: {len(stats['medicines']):,}")
    print(f"   • Diseases: {len(stats['diseases']):,}")
    print(f"   • Manufacturers: {len(stats['manufacturers']):,}")
    print(f"   • Active Ingredients: {len(stats['ingredients']):,}")
    
    print(f"\n   Top 10 Most Used Properties:")
    for prop, count in stats['properties_used'].most_common(10):
        print(f"   • {prop}: {count:,}")
    
    print(f"\n   Relationships:")
    for rel, count in stats['relationships'].items():
        print(f"   • {rel}: {count:,}")

# ============================================
# GRAPH VALIDATION
# ============================================

def validate_graph(g):
    """Validate the generated graph"""
    print("\n4. Validating Graph...")
    print("-" * 70)
    
    issues = []
    
    # Check for medicines without names
    medicines_without_names = 0
    for med_uri in g.subjects(RDF.type, MED.Medicine):
        name = g.value(med_uri, MED.medName)
        if not name:
            medicines_without_names += 1
    
    if medicines_without_names > 0:
        issues.append(f"⚠️  {medicines_without_names} medicines without names")
    else:
        print("   ✓ All medicines have names")
    
    # Check functional property (manufacturedBy)
    functional_violations = 0
    for med_uri in g.subjects(RDF.type, MED.Medicine):
        manufacturers = list(g.objects(med_uri, MED.manufacturedBy))
        if len(manufacturers) > 1:
            functional_violations += 1
    
    if functional_violations > 0:
        issues.append(f"⚠️  {functional_violations} functional property violations (manufacturedBy)")
    else:
        print("   ✓ Functional property (manufacturedBy) satisfied")
    
    # Check for orphaned entities
    diseases_without_medicines = 0
    for disease_uri in g.subjects(RDF.type, MED.Disease):
        medicines = list(g.subjects(MED.treats, disease_uri))
        if len(medicines) == 0:
            diseases_without_medicines += 1
    
    if diseases_without_medicines > 0:
        issues.append(f"⚠️  {diseases_without_medicines} diseases without associated medicines")
    else:
        print("   ✓ All diseases have associated medicines")
    
    if issues:
        print("\n   Issues found:")
        for issue in issues:
            print(f"   {issue}")
    else:
        print("   ✓ Graph validation passed")
    
    return len(issues) == 0

# ============================================
# MAIN EXECUTION
# ============================================

if __name__ == "__main__":
    # Generate graph from CSV
    csv_file = "medicines.csv"
    output_file = "medicines_data_generated.ttl"
    
    try:
        # Generate graph (limit to first 1000 for testing, remove limit for full dataset)
        g, gen_stats = generate_graph_from_csv(csv_file, limit=None)
        
        # Analyze graph
        stats = analyze_graph(g)
        
        # Print statistics
        print_statistics(stats)
        
        # Validate graph
        is_valid = validate_graph(g)
        
        # Save graph
        print(f"\n5. Saving graph to {output_file}...")
        g.serialize(destination=output_file, format='turtle')
        print(f"   ✓ Graph saved successfully")
        
        # Summary
        print("\n" + "=" * 70)
        print("GRAPH GENERATION SUMMARY")
        print("=" * 70)
        print(f"""
✓ Generated {stats['total_triples']:,} RDF triples
✓ Created {len(stats['medicines']):,} medicine entities
✓ Created {len(stats['diseases']):,} disease entities
✓ Created {len(stats['manufacturers']):,} manufacturer entities
✓ Created {len(stats['ingredients']):,} ingredient entities
✓ Graph validation: {'PASSED' if is_valid else 'ISSUES FOUND'}
✓ Graph saved to: {output_file}

The graph is ready for:
• Loading into Protege
• Querying with SPARQL
• Linking to external datasets
• Visualization
""")
        
    except FileNotFoundError:
        print(f"\n✗ Error: {csv_file} not found")
        print("   Please ensure medicines.csv is in the current directory")
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()

