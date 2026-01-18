#!/usr/bin/env python3
"""
End User Application with Graph Backend
A Flask web application that demonstrates the medicines knowledge graph
"""

from flask import Flask, render_template, request, jsonify
from rdflib import Graph, Namespace, RDF, Literal
from rdflib.namespace import XSD
from collections import Counter
import json

app = Flask(__name__)

# Define namespaces
MED = Namespace("http://www.semanticweb.org/medicines/ontology#")

# Load the knowledge graph
print("Loading knowledge graph...")
g = Graph()
try:
    g.parse("medicines_data_linked.ttl", format="turtle")
    print(f"✓ Loaded {len(g):,} triples")
except:
    # Fallback to smaller file if large one doesn't exist
    try:
        g.parse("medicines_ontology_with_individuals.ttl", format="turtle")
        print(f"✓ Loaded {len(g):,} triples (sample data)")
    except Exception as e:
        print(f"✗ Error loading graph: {e}")
        g = None

# ============================================
# HELPER FUNCTIONS
# ============================================

def get_medicine_name(uri):
    """Get medicine name from URI"""
    name = g.value(uri, MED.medName)
    if name:
        return str(name)
    return str(uri).split('#')[-1].replace('_', ' ')

def get_disease_name(uri):
    """Get disease name from URI"""
    name = g.value(uri, MED.diseaseName)
    if name:
        return str(name)
    return str(uri).split('#')[-1].replace('_', ' ')

def get_manufacturer_name(uri):
    """Get manufacturer name from URI"""
    name = g.value(uri, MED.manufacturerName)
    if name:
        return str(name)
    return str(uri).split('#')[-1].replace('_', ' ')

# ============================================
# ROUTES
# ============================================

@app.route('/')
def index():
    """Home page"""
    if not g:
        return render_template('error.html', message="Knowledge graph not loaded")
    
    # Get statistics
    stats = {
        'medicines': len(list(g.subjects(RDF.type, MED.Medicine))),
        'diseases': len(list(g.subjects(RDF.type, MED.Disease))),
        'manufacturers': len(list(g.subjects(RDF.type, MED.Manufacturer))),
        'triples': len(g)
    }
    
    return render_template('index.html', stats=stats)

@app.route('/search')
def search():
    """Search medicines, diseases, and manufacturers"""
    query = request.args.get('q', '').strip()
    if not query:
        return jsonify({'error': 'No search query provided'}), 400
    
    results = {
        'medicines': [],
        'diseases': [],
        'manufacturers': []
    }
    query_lower = query.lower()
    
    # Search medicines by name
    for med_uri in g.subjects(RDF.type, MED.Medicine):
        med_name = get_medicine_name(med_uri)
        if query_lower in med_name.lower():
            # Get medicine details
            disease_uris = list(g.objects(med_uri, MED.treats))
            mfg_uri = g.value(med_uri, MED.manufacturedBy)
            price_uri = g.value(med_uri, MED.hasPrice)
            
            medicine = {
                'name': med_name,
                'uri': str(med_uri),
                'diseases': [get_disease_name(d) for d in disease_uris],
                'manufacturer': get_manufacturer_name(mfg_uri) if mfg_uri else None
            }
            
            # Get price
            if price_uri:
                price = g.value(price_uri, MED.finalPrice)
                if price:
                    medicine['price'] = float(price)
            
            results['medicines'].append(medicine)
    
    # Search diseases
    for disease_uri in g.subjects(RDF.type, MED.Disease):
        disease_name = get_disease_name(disease_uri)
        if query_lower in disease_name.lower():
            medicine_count = len(list(g.subjects(MED.treats, disease_uri)))
            results['diseases'].append({
                'name': disease_name,
                'uri': str(disease_uri),
                'medicine_count': medicine_count
            })
    
    # Search manufacturers
    for mfg_uri in g.subjects(RDF.type, MED.Manufacturer):
        mfg_name = get_manufacturer_name(mfg_uri)
        if query_lower in mfg_name.lower():
            product_count = len(list(g.subjects(MED.manufacturedBy, mfg_uri)))
            results['manufacturers'].append({
                'name': mfg_name,
                'uri': str(mfg_uri),
                'product_count': product_count
            })
    
    # Limit results
    results['medicines'] = results['medicines'][:30]
    results['diseases'] = results['diseases'][:20]
    results['manufacturers'] = results['manufacturers'][:20]
    
    return jsonify(results)

@app.route('/diseases')
def diseases():
    """List all diseases"""
    diseases_list = []
    for disease_uri in g.subjects(RDF.type, MED.Disease):
        disease_name = get_disease_name(disease_uri)
        # Count medicines for this disease
        medicine_count = len(list(g.subjects(MED.treats, disease_uri)))
        diseases_list.append({
            'name': disease_name,
            'medicine_count': medicine_count,
            'uri': str(disease_uri)
        })
    
    # Sort by medicine count
    diseases_list.sort(key=lambda x: x['medicine_count'], reverse=True)
    
    return jsonify({'diseases': diseases_list})

@app.route('/medicines/<disease>')
def medicines_for_disease(disease):
    """Get medicines for a specific disease"""
    results = []
    
    # Find disease URI
    disease_uri = None
    for d_uri in g.subjects(RDF.type, MED.Disease):
        if get_disease_name(d_uri).lower() == disease.lower():
            disease_uri = d_uri
            break
    
    if not disease_uri:
        return jsonify({'error': 'Disease not found'}), 404
    
    # Find medicines that treat this disease
    for med_uri in g.subjects(MED.treats, disease_uri):
        med_name = get_medicine_name(med_uri)
        mfg_uri = g.value(med_uri, MED.manufacturedBy)
        price_uri = g.value(med_uri, MED.hasPrice)
        
        medicine = {
            'name': med_name,
            'uri': str(med_uri),
            'manufacturer': get_manufacturer_name(mfg_uri) if mfg_uri else None
        }
        
        # Get price
        if price_uri:
            price = g.value(price_uri, MED.finalPrice)
            if price:
                medicine['price'] = float(price)
        
        results.append(medicine)
    
    # Sort by price if available
    results.sort(key=lambda x: x.get('price', float('inf')))
    
    return jsonify({
        'disease': get_disease_name(disease_uri),
        'medicines': results
    })

@app.route('/medicine/<path:medicine_name>')
def medicine_details(medicine_name):
    """Get detailed information about a medicine"""
    # Find medicine URI
    med_uri = None
    for m_uri in g.subjects(RDF.type, MED.Medicine):
        if get_medicine_name(m_uri).lower().replace(' ', '_') == medicine_name.lower():
            med_uri = m_uri
            break
    
    if not med_uri:
        return jsonify({'error': 'Medicine not found'}), 404
    
    # Get all details
    details = {
        'name': get_medicine_name(med_uri),
        'uri': str(med_uri),
        'diseases': [],
        'manufacturer': None,
        'ingredients': [],
        'price': None,
        'mrp': None,
        'prescription_required': None
    }
    
    # Diseases
    for disease_uri in g.objects(med_uri, MED.treats):
        details['diseases'].append(get_disease_name(disease_uri))
    
    # Manufacturer
    mfg_uri = g.value(med_uri, MED.manufacturedBy)
    if mfg_uri:
        details['manufacturer'] = get_manufacturer_name(mfg_uri)
    
    # Ingredients
    for ingredient_uri in g.objects(med_uri, MED.hasActiveIngredient):
        ingredient_name = g.value(ingredient_uri, MED.ingredientName)
        if ingredient_name:
            details['ingredients'].append(str(ingredient_name))
    
    # Price
    price_uri = g.value(med_uri, MED.hasPrice)
    if price_uri:
        price = g.value(price_uri, MED.finalPrice)
        if price:
            details['price'] = float(price)
        mrp = g.value(price_uri, MED.mrp)
        if mrp:
            details['mrp'] = float(mrp)
    
    # Prescription requirement
    presc_uri = g.value(med_uri, MED.hasPrescriptionRequirement)
    if presc_uri:
        presc_value = g.value(presc_uri, MED.requiresPrescriptionProp)
        if presc_value:
            details['prescription_required'] = str(presc_value).lower() == 'true'
    
    return jsonify(details)

@app.route('/statistics')
def statistics():
    """Get knowledge graph statistics"""
    stats = {
        'total_medicines': len(list(g.subjects(RDF.type, MED.Medicine))),
        'total_diseases': len(list(g.subjects(RDF.type, MED.Disease))),
        'total_manufacturers': len(list(g.subjects(RDF.type, MED.Manufacturer))),
        'total_triples': len(g),
        'top_diseases': [],
        'top_manufacturers': []
    }
    
    # Top diseases by medicine count
    disease_counts = Counter()
    for disease_uri in g.subjects(RDF.type, MED.Disease):
        count = len(list(g.subjects(MED.treats, disease_uri)))
        disease_counts[get_disease_name(disease_uri)] = count
    
    stats['top_diseases'] = [{'name': name, 'count': count} 
                            for name, count in disease_counts.most_common(10)]
    
    # Top manufacturers by product count
    mfg_counts = Counter()
    for mfg_uri in g.subjects(RDF.type, MED.Manufacturer):
        count = len(list(g.subjects(MED.manufacturedBy, mfg_uri)))
        mfg_counts[get_manufacturer_name(mfg_uri)] = count
    
    stats['top_manufacturers'] = [{'name': name, 'count': count} 
                                  for name, count in mfg_counts.most_common(10)]
    
    return jsonify(stats)

@app.route('/compare')
def compare():
    """Compare medicines"""
    medicine_names = request.args.getlist('medicines')
    if not medicine_names:
        return jsonify({'error': 'No medicines provided'}), 400
    
    results = []
    for med_name in medicine_names:
        # Find medicine
        med_uri = None
        for m_uri in g.subjects(RDF.type, MED.Medicine):
            if get_medicine_name(m_uri).lower() == med_name.lower():
                med_uri = m_uri
                break
        
        if med_uri:
            mfg_uri = g.value(med_uri, MED.manufacturedBy)
            price_uri = g.value(med_uri, MED.hasPrice)
            
            medicine = {
                'name': get_medicine_name(med_uri),
                'manufacturer': get_manufacturer_name(mfg_uri) if mfg_uri else None,
                'price': None
            }
            
            if price_uri:
                price = g.value(price_uri, MED.finalPrice)
                if price:
                    medicine['price'] = float(price)
            
            results.append(medicine)
    
    return jsonify({'medicines': results})

# ============================================
# ERROR HANDLERS
# ============================================

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

# ============================================
# MAIN
# ============================================

if __name__ == '__main__':
    if not g:
        print("⚠️  Warning: Knowledge graph not loaded. Some features may not work.")
    
    print("\n" + "=" * 70)
    print("MEDICINES KNOWLEDGE BASE - WEB APPLICATION")
    print("=" * 70)
    print("\nStarting Flask server...")
    print("Open your browser and go to: http://localhost:5001")
    print("\nPress Ctrl+C to stop the server")
    print("=" * 70 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5001)

