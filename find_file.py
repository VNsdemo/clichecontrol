import requests
import os

session = requests.Session()
r = session.post('http://127.0.0.1:8000/api/auth/login', json={'username': 'testadmin', 'password': 'testpassword123'})
print('Login:', r.status_code)

# Get CSRF token
r = session.get('http://127.0.0.1:8000/api/csrf')
csrf = r.json()['csrf']
print('CSRF:', csrf)

# Test with a file that has NOT been imported
for f in os.listdir('private/uploads/source-snapshots/dbftp'):
    if f.endswith('.xlsx'):
        file_path = os.path.join('private/uploads/source-snapshots/dbftp', f)
        with open(file_path, 'rb') as fp:
            files = {'file': ('DBFTP.xlsx', fp, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')}
            headers = {'X-CSRF-Token': csrf}
            r = session.post('http://127.0.0.1:8000/api/integrations/dbftp/preview', files=files, headers=headers)
            if r.status_code == 200:
                d = r.json()
                if not d.get('already_imported'):
                    print('Found non-imported file:', f)
                    print('SHA256:', d['sha256'])
                    break