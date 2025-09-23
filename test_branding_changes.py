#!/usr/bin/env python3
"""
Test that all BMI Chat references have been replaced with Chat360
"""

import os
import re
from pathlib import Path

def check_file_for_bmi_references(file_path):
    """Check a file for BMI Chat references"""
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
            
        # Look for BMI Chat patterns (case insensitive)
        patterns = [
            r'BMI\s+Chat',
            r'bmi-chat',
            r'bmichat',
            r'BMI Chat',
        ]
        
        found_issues = []
        for pattern in patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                line_num = content[:match.start()].count('\n') + 1
                line_content = content.split('\n')[line_num - 1].strip()
                found_issues.append({
                    'pattern': pattern,
                    'line': line_num,
                    'content': line_content
                })
        
        return found_issues
    except Exception as e:
        return [{'error': str(e)}]

def main():
    """Main test function"""
    print("🔍 Testing Branding Changes: BMI Chat → Chat360")
    print("=" * 60)
    
    # Frontend files to check
    frontend_files = [
        'frontend/index.html',
        'frontend/package.json',
        'frontend/src/pages/Dashboard.tsx',
        'frontend/src/components/layout/Header.tsx',
        'frontend/src/components/layout/Sidebar.tsx',
        'frontend/src/pages/Widgets.tsx',
        'frontend/src/pages/Login.tsx',
    ]
    
    # Root files to check
    root_files = [
        'README.md',
        'PROJECT_OVERVIEW.md',
    ]
    
    all_files = frontend_files + root_files
    total_issues = 0
    
    for file_path in all_files:
        if os.path.exists(file_path):
            print(f"\n📄 Checking {file_path}...")
            issues = check_file_for_bmi_references(file_path)
            
            if issues:
                if 'error' in issues[0]:
                    print(f"   ❌ Error reading file: {issues[0]['error']}")
                else:
                    print(f"   ⚠️  Found {len(issues)} BMI references:")
                    for issue in issues:
                        print(f"      Line {issue['line']}: {issue['content']}")
                    total_issues += len(issues)
            else:
                print(f"   ✅ No BMI references found")
        else:
            print(f"\n📄 {file_path} - File not found")
    
    print(f"\n" + "=" * 60)
    if total_issues == 0:
        print("🎉 SUCCESS: All BMI Chat references have been replaced with Chat360!")
        print("✅ Branding update complete")
    else:
        print(f"⚠️  Found {total_issues} remaining BMI references")
        print("🔧 Please review and update the files listed above")
    
    # Test the frontend is accessible
    print(f"\n🌐 Frontend URLs to test:")
    print(f"   - Login: http://localhost:3000/login")
    print(f"   - Dashboard: http://localhost:3000/dashboard")
    print(f"   - Chat: http://localhost:3000/chat")
    
    return total_issues == 0

if __name__ == "__main__":
    main()
