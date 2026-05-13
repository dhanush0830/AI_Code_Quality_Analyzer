"""
SAMPLE DEMO FILE - Python code with intentional issues for demonstration.
This file showcases what the AI Code Analyzer can detect.
"""

import os
import sys
import json
import pickle
import random
import hashlib
import subprocess
import time
import requests  # unused import (intentional for demo)
import numpy     # unused import (intentional for demo)

# SECURITY ISSUE: Hardcoded credentials
DATABASE_PASSWORD = "super_secret_password123"
API_KEY = "sk-1234567890abcdef1234567890abcdef"
SECRET_KEY = "short"  # Weak secret key

# SECURITY ISSUE: Weak hash
def hash_password(password):
    return hashlib.md5(password.encode()).hexdigest()  # MD5 is broken!

# ERROR: Mutable default argument
def add_item(item, inventory=[]):  # WRONG! list is shared across calls
    inventory.append(item)
    return inventory

# PERFORMANCE: Nested loops O(n²)
def find_duplicates(list1, list2):
    duplicates = []
    for item1 in list1:           # O(n)
        for item2 in list2:       # O(m) - now O(n*m) total!
            if item1 == item2:
                duplicates.append(item1)
    return duplicates  # Should use: set(list1) & set(list2) - O(n)

# PERFORMANCE: String concatenation in loop
def build_report(items):
    result = ""
    for item in items:  # Creates new string every iteration!
        result += str(item) + "\n"  # O(n²) memory!
    return result

# SECURITY: SQL injection vulnerability
def get_user(username, cursor):
    # DANGEROUS! Never do this
    query = f"SELECT * FROM users WHERE username = '{username}'"
    cursor.execute(query)  # SQL Injection!
    return cursor.fetchone()

# SECURITY: Shell injection
def run_command(user_input):
    subprocess.call(f"ls {user_input}", shell=True)  # RCE vulnerability!

# ERROR: Bare except clause
def read_config(path):
    try:
        with open(path) as f:
            return json.load(f)
    except:  # Catches EVERYTHING including KeyboardInterrupt!
        pass

# UNUSED: Dead function (never called)
def legacy_processor(data):
    """This function was replaced 6 months ago but never removed."""
    result = []
    for i in range(len(data)):  # Should use: for item in data
        result.append(data[i] * 2)
    return result

# UNUSED: Another dead function
def old_api_client(url):
    """Replaced by new_api_client() but forgotten."""
    import urllib.request
    return urllib.request.urlopen(url).read()

# PERFORMANCE: Reading entire file at once
def count_lines(filepath):
    content = open(filepath).read()  # Loads ENTIRE file into RAM!
    return len(content.split('\n'))

# SECURITY: Insecure deserialization
def load_user_session(session_data):
    return pickle.loads(session_data)  # RCE if data is from user!

# SECURITY: Using random for security token
def generate_token():
    return str(random.random())  # NOT cryptographically secure!

# ERROR: Using == None instead of is None
def process_result(result):
    if result == None:  # Should use: is None
        return "empty"
    return result

# PERFORMANCE: Sorting with lambda (could use attrgetter)
def sort_users(users):
    return sorted(users, key=lambda u: u.last_name)  # Slower than attrgetter

# TODO: Implement proper input validation
def register_user(username, email, password):
    # FIXME: This doesn't validate anything!
    # HACK: Just shoving it straight to DB
    hash_pwd = hash_password(password)  # Using broken MD5!
    # TODO: Actually save to database
    print(f"Registered: {username} with password: {password}")  # Logging password!

# ERROR: Long function doing too many things (violates SRP)
def mega_process(input_data, config_path, output_dir, debug_mode, 
                 retry_count, timeout, encoding, validate, transform, notify):
    """Function with 10 parameters - God function antipattern."""
    # ... 200 lines of code would go here
    result = []
    for i in range(len(input_data)):
        item = input_data[i]
        # Process each item
        processed = str(item).upper()
        result.append(processed)
    
    # Build output string the slow way
    output = ""
    for r in result:
        output += r + ","
    
    return output

# This is the only function that's actually used
def main():
    items = [1, 2, 3, 4, 5]
    print(build_report(items))
    print(hash_password("test123"))
    print(generate_token())

if __name__ == "__main__":
    main()
