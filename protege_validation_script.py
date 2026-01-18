#!/usr/bin/env python3
"""
Protege Validation Helper Script
This script helps validate the ontology and provides SPARQL queries for validation
"""

from rdflib import Graph, Namespace, RDF, RDFS, OWL
from rdflib.namespace import XSD

# Load ontology
print("=" * 60)
print("PROTEGE VALIDATION HELPER")
print("=" * 60)

# Define namespaces
MED = Namespace("http://www.semanticweb.org/medicines/ontology#")

# Load ontology file
print("\n1. Loading ontology...")
g = Graph()
try:
    g.parse("medicines_ontology_with_individuals.ttl", format="turtle")
    print(f"   ✓ Loaded {len(g):,} triples")
except Exception as e:
    print(f"   ✗ Error loading ontology: {e}")
    exit(1)

# Validation queries
print("\n2. Running validation queries...")
print("-" * 60)

# Query 1: Count classes
print("\nQuery 1: Count Classes")
q1 = """
PREFIX owl: <http://www.w3.org/2002/07/owl#>
SELECT (COUNT(DISTINCT ?class) AS ?count) WHERE {
    ?class a owl:Class .
}
"""
results = list(g.query(q1))
if results:
    print(f"   Total Classes: {results[0][0]}")

# Query 2: Count object properties
print("\nQuery 2: Count Object Properties")
q2 = """
PREFIX owl: <http://www.w3.org/2002/07/owl#>
SELECT (COUNT(DISTINCT ?prop) AS ?count) WHERE {
    ?prop a owl:ObjectProperty .
}
"""
results = list(g.query(q2))
if results:
    print(f"   Total Object Properties: {results[0][0]}")

# Query 3: Count datatype properties
print("\nQuery 3: Count Datatype Properties")
q3 = """
PREFIX owl: <http://www.w3.org/2002/07/owl#>
SELECT (COUNT(DISTINCT ?prop) AS ?count) WHERE {
    ?prop a owl:DatatypeProperty .
}
"""
results = list(g.query(q3))
if results:
    print(f"   Total Datatype Properties: {results[0][0]}")

# Query 4: Count individuals
print("\nQuery 4: Count Medicine Individuals")
q4 = """
PREFIX med: <http://www.semanticweb.org/medicines/ontology#>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
SELECT (COUNT(?medicine) AS ?count) WHERE {
    ?medicine rdf:type med:Medicine .
}
"""
results = list(g.query(q4))
if results:
    print(f"   Total Medicine Individuals: {results[0][0]}")

# Query 5: Check functional properties
print("\nQuery 5: Validate Functional Property (manufacturedBy)")
q5 = """
PREFIX med: <http://www.semanticweb.org/medicines/ontology#>
SELECT ?medicine (COUNT(?mfg) AS ?mfgCount) WHERE {
    ?medicine med:manufacturedBy ?mfg .
}
GROUP BY ?medicine
HAVING (COUNT(?mfg) > 1)
"""
results = list(g.query(q5))
if results:
    print(f"   ⚠️  WARNING: {len(results)} medicines have multiple manufacturers (violates functional property)")
    for row in results[:5]:
        print(f"      - {row[0]}")
else:
    print("   ✓ All medicines have at most one manufacturer (functional property satisfied)")

# Query 6: Check for medicines without names
print("\nQuery 6: Check for Medicines Without Names")
q6 = """
PREFIX med: <http://www.semanticweb.org/medicines/ontology#>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
SELECT ?medicine WHERE {
    ?medicine rdf:type med:Medicine .
    OPTIONAL { ?medicine med:medName ?name }
    FILTER (!BOUND(?name))
}
"""
results = list(g.query(q6))
if results:
    print(f"   ⚠️  WARNING: {len(results)} medicines missing names")
    for row in results[:5]:
        print(f"      - {row[0]}")
else:
    print("   ✓ All medicines have names")

# Query 7: Check dosage form enumeration
print("\nQuery 7: Check Dosage Form Enumeration")
q7 = """
PREFIX med: <http://www.semanticweb.org/medicines/ontology#>
SELECT DISTINCT ?form WHERE {
    ?medicine med:hasDosageForm ?form .
}
ORDER BY ?form
"""
results = list(g.query(q7))
print(f"   Found {len(results)} dosage forms:")
for row in results:
    form_name = str(row[0]).split('#')[-1] if '#' in str(row[0]) else str(row[0])
    print(f"      - {form_name}")

# Query 8: Check union class (TopicalMedicine)
print("\nQuery 8: Check Union Class (TopicalMedicine)")
q8 = """
PREFIX med: <http://www.semanticweb.org/medicines/ontology#>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
SELECT (COUNT(?medicine) AS ?count) WHERE {
    ?medicine rdf:type med:TopicalMedicine .
}
"""
results = list(g.query(q8))
if results:
    print(f"   Medicines classified as TopicalMedicine: {results[0][0]}")

# Query 9: Check intersection class (PrescriptionMedicine)
print("\nQuery 9: Check Intersection Class (PrescriptionMedicine)")
q9 = """
PREFIX med: <http://www.semanticweb.org/medicines/ontology#>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
SELECT (COUNT(?medicine) AS ?count) WHERE {
    ?medicine rdf:type med:PrescriptionMedicine .
}
"""
results = list(g.query(q9))
if results:
    print(f"   Medicines classified as PrescriptionMedicine: {results[0][0]}")

# Query 10: Check complement class (OverTheCounterMedicine)
print("\nQuery 10: Check Complement Class (OverTheCounterMedicine)")
q10 = """
PREFIX med: <http://www.semanticweb.org/medicines/ontology#>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
SELECT (COUNT(?medicine) AS ?count) WHERE {
    ?medicine rdf:type med:OverTheCounterMedicine .
}
"""
results = list(g.query(q10))
if results:
    print(f"   Medicines classified as OverTheCounterMedicine: {results[0][0]}")

# Query 11: Check range restrictions (treats property)
print("\nQuery 11: Validate Range Restriction (treats property)")
q11 = """
PREFIX med: <http://www.semanticweb.org/medicines/ontology#>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
SELECT ?medicine ?disease WHERE {
    ?medicine med:treats ?disease .
    OPTIONAL { ?disease rdf:type med:Disease }
    FILTER (!BOUND(?disease) || !EXISTS { ?disease rdf:type med:Disease })
}
LIMIT 10
"""
results = list(g.query(q11))
if results:
    print(f"   ⚠️  WARNING: {len(results)} treats relationships may violate range restriction")
    for row in results[:5]:
        print(f"      - {row[0]} treats {row[1]}")
else:
    print("   ✓ All treats relationships connect Medicine to Disease (range restriction satisfied)")

# Summary
print("\n" + "=" * 60)
print("VALIDATION SUMMARY")
print("=" * 60)
print("\nUse these results to verify your ontology in Protege:")
print("1. Check that all counts match expected values")
print("2. Verify functional properties are satisfied")
print("3. Ensure all required properties are present")
print("4. Validate complex classes (union, intersection, complement)")
print("\nNext steps:")
print("- Open medicines_ontology_with_individuals.ttl in Protege")
print("- Start HermiT reasoner")
print("- Check inferred types for individuals")
print("- Verify consistency")
print("\nSee Protege_Tasks_Guide.md for detailed instructions")

