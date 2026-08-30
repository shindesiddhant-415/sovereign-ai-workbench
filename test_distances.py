import chromadb

chroma_client = chromadb.PersistentClient(path="./chroma_db")
kb_collection = chroma_client.get_or_create_collection(name="sop_knowledge_base")

query = "corrosion inspection findings on heat exchanger tube bundle"
results = kb_collection.query(query_texts=[query], n_results=2)

for doc, dist in zip(results["documents"][0], results["distances"][0]):
    print(f"Distance: {dist:.4f}")
    print(f"Doc preview: {doc[:80]}...")
    print("---")