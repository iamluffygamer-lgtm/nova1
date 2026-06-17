import requests
import time
import subprocess
import os

# Clean up dbs
for f in ["cms.db", "nova_auth.db"]:
    if os.path.exists(f):
        os.remove(f)

print("Starting Nova CMS server...")
server = subprocess.Popen(["python", "-m", "nova", "examples/cms.nova"])
time.sleep(2) # wait for server to start

try:
    print("\n--- Testing Flow ---")
    smit_session = requests.Session()
    
    # 1. Register user: smit
    print("1. Registering user 'smit'")
    r = smit_session.post("http://127.0.0.1:8080/register", data={"username": "smit", "password": "password123"})
    
    # 2. Login
    print("2. Logging in as 'smit'")
    r = smit_session.post("http://127.0.0.1:8080/login", data={"username": "smit", "password": "password123"})
    print("Login response URL:", r.url)
    
    # 3. Create post
    print("3. Creating post 'Hello Nova'")
    r = smit_session.post("http://127.0.0.1:8080/post/new", data={"title": "Hello Nova", "content": "This is a post from smit."})
    print("Post creation response URL:", r.url)
    
    # 4. Logout (create new session for next user instead of explicitly hitting logout, or hit logout)
    print("4. Logging out 'smit'")
    smit_session.get("http://127.0.0.1:8080/logout")
    
    # 5. Register user: kapil
    kapil_session = requests.Session()
    print("5. Registering user 'kapil'")
    r = kapil_session.post("http://127.0.0.1:8080/register", data={"username": "kapil", "password": "password123"})
    
    # 6. Login as kapil
    print("6. Logging in as 'kapil'")
    r = kapil_session.post("http://127.0.0.1:8080/login", data={"username": "kapil", "password": "password123"})
    
    # 7. Cannot edit or delete smit's post (post id 1)
    print("7. Attempting to edit smit's post as kapil (expect 403)")
    r = kapil_session.post("http://127.0.0.1:8080/post/1/edit", data={"title": "Hacked", "content": "Hacked by kapil"})
    print("Edit status code:", r.status_code)
    
    print("Attempting to delete smit's post as kapil (expect 403)")
    r = kapil_session.post("http://127.0.0.1:8080/post/1/delete")
    print("Delete status code:", r.status_code)
    
    # 8. smit logs in
    print("8. Logging in again as 'smit'")
    smit_session = requests.Session()
    smit_session.post("http://127.0.0.1:8080/login", data={"username": "smit", "password": "password123"})
    
    # 9. Can edit and delete own post
    print("9. Editing smit's post as smit")
    r = smit_session.post("http://127.0.0.1:8080/post/1/edit", data={"title": "Hello Nova Updated", "content": "Updated content."})
    print("Edit URL:", r.url)
    
    print("Verifying edit on homepage")
    r = smit_session.get("http://127.0.0.1:8080/")
    if "Hello Nova Updated" in r.text:
        print("Edit successful!")
        
    print("Deleting smit's post as smit")
    r = smit_session.post("http://127.0.0.1:8080/post/1/delete")
    print("Delete URL:", r.url)
    
    r = smit_session.get("http://127.0.0.1:8080/")
    if "Hello Nova Updated" not in r.text:
        print("Delete successful!")
        
finally:
    print("Shutting down server...")
    server.terminate()
    server.wait()
