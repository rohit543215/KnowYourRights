from dotenv import load_dotenv
load_dotenv()
import os

# ============================================
# 1. LOAD BOTH LAW PDF DOCUMENTS
# ============================================
from langchain_community.document_loaders import PyPDFLoader

# Load BNS
loader_bns = PyPDFLoader(r'RAG PROJECTS/knowyourrights/250883_english_01042024.pdf')
bns_documents = loader_bns.load()
print(f"✅ Loaded {len(bns_documents)} pages from BNS")

# Load BNSS
loader_bnss = PyPDFLoader(r'RAG PROJECTS/knowyourrights/250884_2_english_01042024.pdf')
bnss_documents = loader_bnss.load()
print(f"✅ Loaded {len(bnss_documents)} pages from BNSS")

# COMBINE both documents into one list
all_documents = bns_documents + bnss_documents
print(f"✅ Total: {len(all_documents)} pages combined")

# ============================================
# 2. SPLIT COMBINED DOCUMENTS
# ============================================
from langchain_text_splitters import RecursiveCharacterTextSplitter

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=800,
    chunk_overlap=150,
    separators=["\nSection", "\nChapter", "\n\n", "\n", " "]
)

docs = text_splitter.split_documents(all_documents)
print(f"✅ Created {len(docs)} total chunks from both laws")

# ============================================
# 3. CREATE EMBEDDINGS
# ============================================
from langchain_huggingface import HuggingFaceEmbeddings

embeddings = HuggingFaceEmbeddings(
    model_name='sentence-transformers/all-MiniLM-L6-v2'
)

# 4. STORE IN FAISS (WITH SAVE/LOAD)  ← NEW!
# ============================================
from langchain_community.vectorstores import FAISS

FAISS_PATH = "faiss_indian_laws"  # Folder where we save the index

# CHECK IF FAISS INDEX ALREADY EXISTS
if os.path.exists(FAISS_PATH):
    print(f"🔄 Loading existing FAISS index from '{FAISS_PATH}'...")
    vectorstore = FAISS.load_local(
        FAISS_PATH, 
        embeddings,
        allow_dangerous_deserialization=True  # Required for security
    )
    print("✅ FAISS index loaded from disk (SUPER FAST!)")
else:
    print("🆕 Creating new FAISS index (this will take time once)...")
    vectorstore = FAISS.from_documents(
        documents=docs,
        embedding=embeddings
    )
    # Save for next time
    vectorstore.save_local(FAISS_PATH)
    print(f"✅ FAISS index saved to '{FAISS_PATH}' for future use")
# ============================================
# 5. RETRIEVER  (SAME AS BEFORE)
# ============================================
retriever = vectorstore.as_retriever(
    search_type='mmr',
    search_kwargs={'k': 4, 'lambda_mult': 0.5}
)

# ============================================
# 6. INITIALIZE LLM  (SAME AS BEFORE)
# ============================================
from langchain_groq import ChatGroq

llm = ChatGroq(
    model='openai/gpt-oss-120b', 
    api_key=os.getenv('GROQ_API_KEY'),
    temperature=0.3
)

# ============================================
# 7. ENHANCED PROMPT FOR MULTIPLE LAWS  (SAME AS BEFORE)
# ============================================
from langchain_core.prompts import PromptTemplate

prompt = PromptTemplate(
    template="""
    You are an AI legal information assistant for Indian citizens. You have knowledge of:
    - Bharatiya Nyaya Sanhita (BNS) - defines crimes and punishments
    - Bharatiya Nagarik Suraksha Sanhita (BNSS) - defines procedures like arrest, bail, trials

    IMPORTANT RULES:
    1. ONLY use the provided context to answer
    2. If the answer is not in the context, say "I don't have this information"
    3. EXPLAIN in simple, everyday language
    4. ALWAYS mention which law (BNS or BNSS) and which section number
    5. END with this disclaimer: "⚠️ This is AI-generated information for educational purposes only. Please consult a qualified lawyer for legal advice specific to your situation."

    CONTEXT (Relevant sections from BNS and/or BNSS):
    {context}

    USER QUESTION:
    {question}

    YOUR RESPONSE:
    """,
    input_variables=['context', 'question']
)

# ============================================
# 8. BUILD RAG CHAIN  (SAME AS BEFORE)
# ============================================
from langchain_core.output_parsers import StrOutputParser
parser = StrOutputParser()

def format_docs(docs):
    return "\n\n---\n\n".join(doc.page_content for doc in docs)

rag_chain = ({
    'context': retriever | format_docs,
    'question': lambda x: x
} | prompt | llm | parser)

print("\n" + "="*60)
print("⚖️  INDIAN CRIMINAL LAW ASSISTANT (BNS + BNSS) USING FAISS")
print("="*60)

# ============================================
# 9. TEST WITH QUESTIONS  (SAME AS BEFORE)
# ============================================

print("\n🔍 Testing with questions that may need both laws:\n")

test_questions = [
    "What is the punishment for murder and what is the arrest procedure?",
    "Can police arrest me without a warrant and what are my rights?",
    "What is theft and can I get bail for it?",
    "What happens if I'm falsely accused of a crime?"
]

for query in test_questions[:2]:
    print(f"❓ Question: {query}")
    print("-" * 50)
    
    try:
        response = rag_chain.invoke(query)
        print(f"💡 Answer: {response}")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    print("\n" + "="*60 + "\n")

# ============================================
# 10. INTERACTIVE MODE  (SAME AS BEFORE)
# ============================================
print("💬 Ask questions about Indian criminal law (BNS + BNSS)")
print("Type 'exit' to quit\n")

while True:
    user_query = input("\n🔍 Your question: ")
    if user_query.lower() in ['exit', 'quit', 'bye']:
        print("👋 Goodbye! Remember: This is not legal advice.")
        break
    
    try:
        response = rag_chain.invoke(user_query)
        print("\n💡 Answer:")
        print(response)
    except Exception as e:
        print(f"❌ Error: {e}")