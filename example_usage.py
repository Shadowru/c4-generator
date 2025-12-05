#!/usr/bin/env python3
"""
Example usage of C4 Diagram Generator
"""

import sys
from pathlib import Path

# Add the src directory to the Python path
src_dir = Path(__file__).parent / "src"

print("Root dir")
print(src_dir)

sys.path.insert(0, str(src_dir))

try:
    from src.main import C4Generator
except ImportError as e:
    print(f"Import error: {e}")
    print("Make sure you're running from the project root directory")
    sys.exit(1)

def main():
    # Инициализация генератора
    generator = C4Generator(
        config_path=None,  # Use default config
        project_root="C:/Work/analyze/dubbo/"  # Current directory
    )
    
    print("=" * 60)
    print("C4 Diagram Generator - Example Usage")
    print("=" * 60)
    
    try:
        # Анализ проекта
        print("\n🔍 Analyzing project...")
        results = generator.analyze_project()
        
        print(f"✅ Found {len(results.get('code', {}).get('services', []))} code services")
        print(f"✅ Found {len(results.get('docker', {}).get('services', []))} Docker services")
        print(f"✅ Found {len(results.get('terraform', {}).get('resources', []))} Terraform resources")
        print(f"✅ Found {len(results.get('relationships', []))} relationships")
        
        # Генерация диаграмм
        print("\n🎨 Generating diagrams...")
        diagram_files = generator.generate_diagrams(
            levels=["context", "container", "component"]
        )
        
        print("\n📁 Generated files:")
        for name, path in diagram_files.items():
            print(f"  📄 {name}: {path}")
        
        # Генерация отчета
        print("\n📊 Generating HTML report...")
        report_file = generator.generate_report()
        print(f"✅ Report saved: {report_file}")
        
        print("\n✨ Done! Open the generated HTML files in your browser.")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()