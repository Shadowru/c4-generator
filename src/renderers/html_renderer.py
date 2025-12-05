import json
from typing import Dict, List, Any, Optional
from pathlib import Path
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class HTMLRenderer:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.html_config = config.get('output', {}).get('html', {})
        
    def render(self, model: Any, level: str = "container") -> str:
        """Render C4 model as HTML report"""
        # Convert model to dict if it's a C4Model object
        if hasattr(model, 'to_dict'):
            model_dict = model.to_dict()
        else:
            model_dict = model
        
        return self._generate_html_report(model_dict, level)
    
    def render_report(self, analysis_results: Dict[str, Any], diagrams: Dict[str, Dict[str, str]]) -> str:
        """Generate comprehensive HTML report"""
        return self._generate_comprehensive_report(analysis_results, diagrams)
    
    def _generate_html_report(self, model: Dict[str, Any], level: str) -> str:
        """Generate HTML report for a specific level"""
        elements = model.get('elements', {})
        relationships = model.get('relationships', [])
        
        # Prepare data for the template
        stats = {
            'total_elements': len(elements),
            'total_relationships': len(relationships),
            'element_types': self._count_element_types(elements),
            'unique_technologies': self._count_unique_technologies(elements)
        }
        
        html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>C4 Diagram - {level.capitalize()} Level</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            line-height: 1.6;
            color: #333;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
        }}
        
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
        }}
        
        .header {{
            text-align: center;
            margin-bottom: 40px;
            padding: 30px;
            background: rgba(255, 255, 255, 0.95);
            border-radius: 15px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
        }}
        
        .header h1 {{
            color: #2d3748;
            font-size: 2.5rem;
            margin-bottom: 10px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        
        .header p {{
            color: #718096;
            font-size: 1.1rem;
        }}
        
        .diagram-section {{
            background: white;
            border-radius: 15px;
            padding: 30px;
            margin-bottom: 30px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
        }}
        
        .section-title {{
            color: #2d3748;
            font-size: 1.8rem;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 3px solid #667eea;
            display: flex;
            align-items: center;
            gap: 10px;
        }}
        
        .section-title i {{
            color: #667eea;
        }}
        
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        
        .stat-card {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 25px;
            border-radius: 10px;
            text-align: center;
            transition: transform 0.3s ease;
        }}
        
        .stat-card:hover {{
            transform: translateY(-5px);
        }}
        
        .stat-number {{
            font-size: 3rem;
            font-weight: bold;
            margin-bottom: 10px;
        }}
        
        .stat-label {{
            font-size: 1.1rem;
            opacity: 0.9;
        }}
        
        .elements-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        
        .element-card {{
            background: white;
            border-radius: 10px;
            padding: 20px;
            border: 2px solid #e2e8f0;
            transition: all 0.3s ease;
            position: relative;
            overflow: hidden;
        }}
        
        .element-card:hover {{
            border-color: #667eea;
            box-shadow: 0 10px 20px rgba(102, 126, 234, 0.1);
            transform: translateY(-3px);
        }}
        
        .element-card::before {{
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            width: 5px;
            height: 100%;
            background: #667eea;
        }}
        
        .element-type {{
            display: inline-block;
            padding: 5px 10px;
            background: #edf2f7;
            border-radius: 20px;
            font-size: 0.8rem;
            font-weight: bold;
            color: #4a5568;
            margin-bottom: 10px;
        }}
        
        .element-name {{
            font-size: 1.3rem;
            font-weight: bold;
            color: #2d3748;
            margin-bottom: 10px;
        }}
        
        .element-description {{
            color: #718096;
            margin-bottom: 15px;
            line-height: 1.5;
        }}
        
        .element-tech {{
            display: flex;
            flex-wrap: wrap;
            gap: 5px;
            margin-top: 15px;
        }}
        
        .tech-tag {{
            padding: 3px 8px;
            background: #e2e8f0;
            border-radius: 4px;
            font-size: 0.8rem;
            color: #4a5568;
        }}
        
        .relationships-table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
        }}
        
        .relationships-table th {{
            background: #f7fafc;
            padding: 15px;
            text-align: left;
            font-weight: bold;
            color: #4a5568;
            border-bottom: 2px solid #e2e8f0;
        }}
        
        .relationships-table td {{
            padding: 15px;
            border-bottom: 1px solid #e2e8f0;
        }}
        
        .relationships-table tr:hover {{
            background: #f7fafc;
        }}
        
        .protocol-badge {{
            display: inline-block;
            padding: 3px 8px;
            background: #c6f6d5;
            color: #22543d;
            border-radius: 4px;
            font-size: 0.8rem;
            font-weight: bold;
        }}
        
        .legend {{
            display: flex;
            flex-wrap: wrap;
            gap: 20px;
            margin-top: 30px;
            padding: 20px;
            background: #f7fafc;
            border-radius: 10px;
        }}
        
        .legend-item {{
            display: flex;
            align-items: center;
            gap: 10px;
        }}
        
        .legend-color {{
            width: 20px;
            height: 20px;
            border-radius: 4px;
        }}
        
        .diagram-embed {{
            width: 100%;
            min-height: 500px;
            border: 2px solid #e2e8f0;
            border-radius: 10px;
            overflow: hidden;
            margin-bottom: 30px;
        }}
        
        .diagram-embed iframe {{
            width: 100%;
            height: 100%;
            border: none;
        }}
        
        .navigation {{
            position: fixed;
            top: 20px;
            right: 20px;
            z-index: 1000;
        }}
        
        .nav-button {{
            background: white;
            border: none;
            padding: 10px 20px;
            border-radius: 25px;
            cursor: pointer;
            font-weight: bold;
            color: #667eea;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
            transition: all 0.3s ease;
            margin-left: 10px;
        }}
        
        .nav-button:hover {{
            background: #667eea;
            color: white;
            transform: translateY(-2px);
        }}
        
        .footer {{
            text-align: center;
            margin-top: 50px;
            padding: 20px;
            color: #718096;
            font-size: 0.9rem;
            border-top: 1px solid #e2e8f0;
        }}
        
        .search-box {{
            width: 100%;
            padding: 15px;
            border: 2px solid #e2e8f0;
            border-radius: 10px;
            font-size: 1rem;
            margin-bottom: 30px;
            transition: border-color 0.3s ease;
        }}
        
        .search-box:focus {{
            outline: none;
            border-color: #667eea;
        }}
        
        .highlight {{
            background: yellow;
            padding: 2px;
        }}
        
        @media (max-width: 768px) {{
            .stats-grid {{
                grid-template-columns: 1fr;
            }}
            
            .elements-grid {{
                grid-template-columns: 1fr;
            }}
            
            .header h1 {{
                font-size: 2rem;
            }}
        }}
        
        /* Animations */
        @keyframes fadeIn {{
            from {{ opacity: 0; transform: translateY(20px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}
        
        .fade-in {{
            animation: fadeIn 0.5s ease forwards;
        }}
        
        .element-card, .stat-card {{
            animation: fadeIn 0.5s ease forwards;
            opacity: 0;
        }}
        
        .element-card:nth-child(1) {{ animation-delay: 0.1s; }}
        .element-card:nth-child(2) {{ animation-delay: 0.2s; }}
        .element-card:nth-child(3) {{ animation-delay: 0.3s; }}
        .element-card:nth-child(4) {{ animation-delay: 0.4s; }}
        .element-card:nth-child(5) {{ animation-delay: 0.5s; }}
        
        /* Custom scrollbar */
        ::-webkit-scrollbar {{
            width: 10px;
        }}
        
        ::-webkit-scrollbar-track {{
            background: #f1f1f1;
        }}
        
        ::-webkit-scrollbar-thumb {{
            background: #667eea;
            border-radius: 5px;
        }}
        
        ::-webkit-scrollbar-thumb:hover {{
            background: #764ba2;
        }}
    </style>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css">
</head>
<body>
    <div class="navigation">
        <button class="nav-button" onclick="window.print()">
            <i class="fas fa-print"></i> Print
        </button>
        <button class="nav-button" onclick="toggleDarkMode()">
            <i class="fas fa-moon"></i> Dark Mode
        </button>
    </div>
    
    <div class="container">
        <div class="header">
            <h1><i class="fas fa-diagram-project"></i> C4 Architecture Diagram</h1>
            <p>{level.capitalize()} Level - Generated from Code Analysis</p>
            <div style="margin-top: 20px; font-size: 0.9rem; color: #718096;">
                <i class="fas fa-calendar"></i> Generated on: <span id="generation-date">{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</span>
            </div>
        </div>
        
        <input type="text" class="search-box" id="searchBox" placeholder="🔍 Search elements, technologies, descriptions...">
        
        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-number">{stats['total_elements']}</div>
                <div class="stat-label">Total Elements</div>
            </div>
            <div class="stat-card">
                <div class="stat-number">{stats['total_relationships']}</div>
                <div class="stat-label">Relationships</div>
            </div>
            <div class="stat-card">
                <div class="stat-number">{stats['element_types']}</div>
                <div class="stat-label">Element Types</div>
            </div>
            <div class="stat-card">
                <div class="stat-number">{stats['unique_technologies']}</div>
                <div class="stat-label">Technologies</div>
            </div>
        </div>
        
        <div class="diagram-section">
            <h2 class="section-title"><i class="fas fa-project-diagram"></i> Architecture Elements</h2>
            <div class="elements-grid" id="elementsContainer">
                {self._generate_elements_html(elements)}
            </div>
        </div>
        
        <div class="diagram-section">
            <h2 class="section-title"><i class="fas fa-exchange-alt"></i> Relationships</h2>
            <table class="relationships-table">
                <thead>
                    <tr>
                        <th>Source</th>
                        <th>Target</th>
                        <th>Description</th>
                        <th>Protocol</th>
                    </tr>
                </thead>
                <tbody>
                    {self._generate_relationships_html(relationships, elements)}
                </tbody>
            </table>
        </div>
        
        <div class="diagram-section">
            <h2 class="section-title"><i class="fas fa-info-circle"></i> Legend</h2>
            <div class="legend">
                {self._generate_legend()}
            </div>
        </div>
        
        <div class="diagram-section">
            <h2 class="section-title"><i class="fas fa-download"></i> Export Options</h2>
            <div style="display: flex; gap: 10px; flex-wrap: wrap;">
                <button class="nav-button" onclick="exportAsJSON()">
                    <i class="fas fa-file-code"></i> Export as JSON
                </button>
                <button class="nav-button" onclick="exportAsCSV()">
                    <i class="fas fa-file-csv"></i> Export as CSV
                </button>
                <button class="nav-button" onclick="copyToClipboard()">
                    <i class="fas fa-copy"></i> Copy Data
                </button>
            </div>
        </div>
        
        <div class="footer">
            <p>Generated by C4 Diagram Generator | <i class="fas fa-code"></i> From Code to Architecture</p>
            <p style="margin-top: 10px; font-size: 0.8rem;">
                <i class="fas fa-sync-alt"></i> Auto-refreshes on changes | 
                <i class="fas fa-shield-alt"></i> Secure | 
                <i class="fas fa-bolt"></i> Fast
            </p>
        </div>
    </div>

    <script>
        // Set generation date
        document.getElementById('generation-date').textContent = new Date().toLocaleString();
        
        // Search functionality
        const searchBox = document.getElementById('searchBox');
        const elementsContainer = document.getElementById('elementsContainer');
        
        searchBox.addEventListener('input', function(e) {{
            const searchTerm = e.target.value.toLowerCase();
            const elements = document.querySelectorAll('.element-card');
            
            elements.forEach(element => {{
                const text = element.textContent.toLowerCase();
                if (text.includes(searchTerm)) {{
                    element.style.display = 'block';
                    
                    // Highlight matching text
                    const regex = new RegExp(`(${{searchTerm}})`, 'gi');
                    const innerHTML = element.innerHTML;
                    element.innerHTML = innerHTML.replace(regex, '<span class="highlight">$1</span>');
                }} else {{
                    element.style.display = 'none';
                }}
            }});
        }});
        
        // Toggle dark mode
        function toggleDarkMode() {{
            document.body.classList.toggle('dark-mode');
            localStorage.setItem('darkMode', document.body.classList.contains('dark-mode'));
            
            // Update button icon
            const button = document.querySelector('[onclick="toggleDarkMode()"]');
            const icon = button.querySelector('i');
            if (document.body.classList.contains('dark-mode')) {{
                icon.className = 'fas fa-sun';
                document.body.style.background = 'linear-gradient(135deg, #1a202c 0%, #2d3748 100%)';
                document.body.style.color = '#e2e8f0';
            }} else {{
                icon.className = 'fas fa-moon';
                document.body.style.background = 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)';
                document.body.style.color = '#333';
            }}
        }}
        
        // Check for saved dark mode preference
        if (localStorage.getItem('darkMode') === 'true') {{
            toggleDarkMode();
        }}
        
        // Export functions
        function exportAsJSON() {{
            const data = {json.dumps(model, indent=2)};
            const blob = new Blob([data], {{ type: 'application/json' }});
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'c4-diagram-{level}.json';
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            URL.revokeObjectURL(url);
        }}
        
        function exportAsCSV() {{
            // Simplified CSV export for elements
            let csv = 'Type,Name,Description,Technology\\n';
            
            const elements = {json.dumps(self._elements_to_csv_data(elements))};
            elements.forEach(element => {{
                csv += `${{element.type}},${{element.name}},"${{element.description}}",${{element.technology}}\\n`;
            }});
            
            const blob = new Blob([csv], {{ type: 'text/csv' }});
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'c4-elements-{level}.csv';
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            URL.revokeObjectURL(url);
        }}
        
        function copyToClipboard() {{
            const data = {{
                elements: {len(elements)},
                relationships: {len(relationships)},
                level: '{level}',
                generated: new Date().toISOString()
            }};
            
            navigator.clipboard.writeText(JSON.stringify(data, null, 2))
                .then(() => alert('Data copied to clipboard!'))
                .catch(err => alert('Failed to copy: ' + err));
        }}
        
        // Add interactive tooltips
        document.querySelectorAll('.element-card').forEach(card => {{
            card.addEventListener('click', function() {{
                const name = this.querySelector('.element-name').textContent;
                alert(`Selected: ${{name}}\\nClick export buttons for more details.`);
            }});
        }});
        
        // Auto-refresh if in watch mode
        if (window.location.search.includes('watch=true')) {{
            setInterval(() => {{
                fetch(window.location.href)
                    .then(response => response.text())
                    .then(html => {{
                        // Simple check for changes
                        const currentTime = document.querySelector('#generation-date').textContent;
                        const parser = new DOMParser();
                        const newDoc = parser.parseFromString(html, 'text/html');
                        const newTime = newDoc.querySelector('#generation-date').textContent;
                        
                        if (newTime !== currentTime) {{
                            if (confirm('Diagram has been updated. Reload page?')) {{
                                window.location.reload();
                            }}
                        }}
                    }});
            }}, 5000); // Check every 5 seconds
        }}
    </script>
</body>
</html>'''
        
        return html
    
    def _generate_elements_html(self, elements: Dict[str, Dict]) -> str:
        """Generate HTML for elements grid"""
        html_parts = []
        
        for elem_id, elem_data in elements.items():
            elem_type = elem_data.get('type', 'unknown').capitalize()
            elem_name = elem_data.get('name', 'Unnamed')
            elem_desc = elem_data.get('description', 'No description')
            elem_tech = elem_data.get('technology', [])
            
            # Get icon based on type
            icon = self._get_icon_for_type(elem_type.lower())
            
            html = f'''
            <div class="element-card" data-id="{elem_id}" data-type="{elem_type}">
                <div class="element-type">
                    <i class="{icon}"></i> {elem_type}
                </div>
                <div class="element-name">{elem_name}</div>
                <div class="element-description">{elem_desc}</div>
                {self._generate_tech_tags(elem_tech)}
                <div style="margin-top: 10px; font-size: 0.8rem; color: #718096;">
                    <i class="fas fa-fingerprint"></i> ID: {elem_id}
                </div>
            </div>
            '''
            html_parts.append(html)
        
        return '\n'.join(html_parts)
    
    def _generate_tech_tags(self, technologies: List[str]) -> str:
        """Generate HTML for technology tags"""
        if not technologies:
            return ''
        
        tags_html = '<div class="element-tech">'
        for tech in technologies[:3]:  # Limit to 3 technologies
            tags_html += f'<span class="tech-tag">{tech}</span>'
        if len(technologies) > 3:
            tags_html += f'<span class="tech-tag">+{len(technologies)-3} more</span>'
        tags_html += '</div>'
        
        return tags_html
    
    def _generate_relationships_html(self, relationships: List[Dict], elements: Dict[str, Dict]) -> str:
        """Generate HTML for relationships table"""
        html_parts = []
        
        for rel in relationships:
            source_id = rel.get('source_id', 'unknown')
            target_id = rel.get('target_id', 'unknown')
            description = rel.get('description', 'No description')
            protocol = rel.get('protocol', 'Unknown')
            
            source_name = elements.get(source_id, {}).get('name', source_id)
            target_name = elements.get(target_id, {}).get('name', target_id)
            
            html = f'''
            <tr>
                <td><strong>{source_name}</strong><br><small>{source_id}</small></td>
                <td><strong>{target_name}</strong><br><small>{target_id}</small></td>
                <td>{description}</td>
                <td><span class="protocol-badge">{protocol}</span></td>
            </tr>
            '''
            html_parts.append(html)
        
        return '\n'.join(html_parts)
    
    def _generate_legend(self) -> str:
        """Generate HTML legend"""
        legend_items = [
            {'color': '#667eea', 'label': 'Container/System', 'icon': 'fas fa-cube'},
            {'color': '#48bb78', 'label': 'Database', 'icon': 'fas fa-database'},
            {'color': '#ed8936', 'label': 'External System', 'icon': 'fas fa-external-link-alt'},
            {'color': '#9f7aea', 'label': 'Queue/Message', 'icon': 'fas fa-exchange-alt'},
            {'color': '#f56565', 'label': 'Person/User', 'icon': 'fas fa-user'},
            {'color': '#4299e1', 'label': 'Component', 'icon': 'fas fa-cogs'},
        ]
        
        html_parts = []
        for item in legend_items:
            html = f'''
            <div class="legend-item">
                <div class="legend-color" style="background: {item['color']};">
                    <i class="{item['icon']}" style="color: white; font-size: 12px; display: flex; align-items: center; justify-content: center; height: 100%;"></i>
                </div>
                <span>{item['label']}</span>
            </div>
            '''
            html_parts.append(html)
        
        return '\n'.join(html_parts)
    
    def _get_icon_for_type(self, elem_type: str) -> str:
        """Get FontAwesome icon for element type"""
        icons = {
            'person': 'fas fa-user',
            'system': 'fas fa-cube',
            'container': 'fas fa-box',
            'component': 'fas fa-cogs',
            'database': 'fas fa-database',
            'external': 'fas fa-external-link-alt',
            'queue': 'fas fa-exchange-alt',
            'service': 'fas fa-server',
            'controller': 'fas fa-gamepad',
            'repository': 'fas fa-archive',
            'entity': 'fas fa-table',
        }
        
        return icons.get(elem_type, 'fas fa-question-circle')
    
    def _count_element_types(self, elements: Dict[str, Dict]) -> int:
        """Count unique element types"""
        types = set()
        for elem in elements.values():
            types.add(elem.get('type', 'unknown'))
        return len(types)
    
    def _count_unique_technologies(self, elements: Dict[str, Dict]) -> int:
        """Count unique technologies"""
        technologies = set()
        for elem in elements.values():
            for tech in elem.get('technology', []):
                technologies.add(tech)
        return len(technologies)
    
    def _elements_to_csv_data(self, elements: Dict[str, Dict]) -> List[Dict]:
        """Convert elements to CSV-friendly data"""
        csv_data = []
        for elem in elements.values():
            csv_data.append({
                'type': elem.get('type', ''),
                'name': elem.get('name', ''),
                'description': elem.get('description', '').replace('"', "'"),
                'technology': ', '.join(elem.get('technology', []))
            })
        return csv_data
    
    def _generate_comprehensive_report(self, analysis_results: Dict[str, Any], diagrams: Dict[str, Dict[str, str]]) -> str:
        """Generate comprehensive HTML report with all diagrams and analysis"""
        
        # Prepare data for the report
        code_data = analysis_results.get('code', {})
        docker_data = analysis_results.get('docker', {})
        terraform_data = analysis_results.get('terraform', {})
        relationships = analysis_results.get('relationships', [])
        
        # Prepare statistics
        code_stats = {
            'services': len(code_data.get('services', [])),
            'controllers': len(code_data.get('controllers', [])),
            'repositories': len(code_data.get('repositories', [])),
            'endpoints': len(code_data.get('endpoints', [])),
            'languages': list(code_data.get('language_stats', {}).keys())
        }
        
        docker_stats = {
            'services': len(docker_data.get('services', [])),
            'networks': len(docker_data.get('networks', [])),
            'volumes': len(docker_data.get('volumes', [])),
            'images': len(docker_data.get('images', []))
        }
        
        terraform_stats = {
            'resources': len(terraform_data.get('resources', [])),
            'modules': len(terraform_data.get('modules', [])),
            'providers': len(terraform_data.get('providers', [])),
            'variables': len(terraform_data.get('variables', []))
        }
        
        # Analyze relationship types
        relationship_types = set()
        for rel in relationships:
            rel_type = rel.get('type', 'unknown')
            relationship_types.add(rel_type)
        
        relationships_stats = {
            'total': len(relationships),
            'types': list(relationship_types)
        }
        
        # Get Mermaid diagrams
        mermaid_diagrams = {}
        for level, formats in diagrams.items():
            if 'mermaid' in formats:
                mermaid_diagrams[level] = formats['mermaid']
        
        # Generate the comprehensive report HTML
        html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>C4 Architecture Analysis Report</title>
    <script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
    <style>
        :root {{
            --primary: #667eea;
            --secondary: #764ba2;
            --success: #48bb78;
            --warning: #ed8936;
            --danger: #f56565;
            --dark: #2d3748;
            --light: #f7fafc;
        }}
        
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            line-height: 1.6;
            color: var(--dark);
            background: var(--light);
        }}
        
        .container {{
            max-width: 1400px;
            margin: 0 auto;
            padding: 20px;
        }}
        
        .header {{
            text-align: center;
            padding: 60px 20px;
            background: linear-gradient(135deg, var(--primary) 0%, var(--secondary) 100%);
            color: white;
            border-radius: 20px;
            margin-bottom: 40px;
            box-shadow: 0 20px 40px rgba(102, 126, 234, 0.2);
        }}
        
        .header h1 {{
            font-size: 3rem;
            margin-bottom: 20px;
            font-weight: 800;
        }}
        
        .header p {{
            font-size: 1.2rem;
            opacity: 0.9;
            max-width: 800px;
            margin: 0 auto;
        }}
        
        .nav-tabs {{
            display: flex;
            background: white;
            border-radius: 15px;
            padding: 10px;
            margin-bottom: 30px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
            position: sticky;
            top: 20px;
            z-index: 100;
        }}
        
        .tab {{
            flex: 1;
            padding: 15px;
            text-align: center;
            cursor: pointer;
            font-weight: 600;
            color: var(--dark);
            transition: all 0.3s ease;
            border-radius: 10px;
        }}
        
        .tab:hover {{
            background: var(--light);
        }}
        
        .tab.active {{
            background: var(--primary);
            color: white;
        }}
        
        .tab-content {{
            display: none;
        }}
        
        .tab-content.active {{
            display: block;
            animation: fadeIn 0.5s ease;
        }}
        
        @keyframes fadeIn {{
            from {{ opacity: 0; transform: translateY(20px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}
        
        .section {{
            background: white;
            border-radius: 15px;
            padding: 30px;
            margin-bottom: 30px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
        }}
        
        .section-title {{
            font-size: 1.8rem;
            margin-bottom: 25px;
            color: var(--dark);
            display: flex;
            align-items: center;
            gap: 10px;
            border-bottom: 3px solid var(--primary);
            padding-bottom: 10px;
        }}
        
        .section-title i {{
            color: var(--primary);
        }}
        
        .stats-container {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        
        .stat-box {{
            background: linear-gradient(135deg, var(--primary) 0%, var(--secondary) 100%);
            color: white;
            padding: 25px;
            border-radius: 10px;
            text-align: center;
        }}
        
        .stat-number {{
            font-size: 2.5rem;
            font-weight: 800;
            margin-bottom: 10px;
        }}
        
        .stat-label {{
            font-size: 1rem;
            opacity: 0.9;
        }}
        
        .diagram-container {{
            width: 100%;
            min-height: 600px;
            border: 2px solid #e2e8f0;
            border-radius: 10px;
            overflow: auto;
            background: white;
            padding: 20px;
            margin-bottom: 20px;
        }}
        
        .diagram-selector {{
            display: flex;
            gap: 10px;
            margin-bottom: 20px;
            flex-wrap: wrap;
        }}
        
        .diagram-btn {{
            padding: 10px 20px;
            background: var(--light);
            border: 2px solid #e2e8f0;
            border-radius: 8px;
            cursor: pointer;
            font-weight: 600;
            transition: all 0.3s ease;
        }}
        
        .diagram-btn:hover {{
            border-color: var(--primary);
            color: var(--primary);
        }}
        
        .diagram-btn.active {{
            background: var(--primary);
            color: white;
            border-color: var(--primary);
        }}
        
        .code-block {{
            background: #1a202c;
            color: #e2e8f0;
            padding: 20px;
            border-radius: 10px;
            overflow-x: auto;
            font-family: 'Monaco', 'Courier New', monospace;
            font-size: 14px;
            line-height: 1.5;
        }}
        
        .analysis-summary {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
        }}
        
        .summary-item {{
            padding: 20px;
            background: var(--light);
            border-radius: 10px;
            border-left: 4px solid var(--primary);
        }}
        
        .summary-item h4 {{
            margin-bottom: 10px;
            color: var(--dark);
        }}
        
        .tech-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
            gap: 15px;
        }}
        
        .tech-card {{
            padding: 15px;
            background: white;
            border: 2px solid #e2e8f0;
            border-radius: 10px;
            text-align: center;
            transition: all 0.3s ease;
        }}
        
        .tech-card:hover {{
            transform: translateY(-5px);
            box-shadow: 0 10px 20px rgba(0,0,0,0.1);
            border-color: var(--primary);
        }}
        
        .tech-icon {{
            font-size: 2rem;
            margin-bottom: 10px;
            color: var(--primary);
        }}
        
        .relationships-table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
            font-size: 14px;
        }}
        
        .relationships-table th {{
            background: #f7fafc;
            padding: 12px 15px;
            text-align: left;
            font-weight: 600;
            color: #4a5568;
            border-bottom: 2px solid #e2e8f0;
            position: sticky;
            top: 0;
        }}
        
        .relationships-table td {{
            padding: 12px 15px;
            border-bottom: 1px solid #e2e8f0;
            vertical-align: top;
        }}
        
        .relationships-table tr:hover {{
            background: #f7fafc;
        }}
        
        .relationship-type {{
            display: inline-block;
            padding: 3px 8px;
            border-radius: 4px;
            font-size: 0.85rem;
            font-weight: 600;
        }}
        
        .relationship-type-http {{ background: #c6f6d5; color: #22543d; }}
        .relationship-type-database {{ background: #bee3f8; color: #2a4365; }}
        .relationship-type-message {{ background: #e9d8fd; color: #44337a; }}
        .relationship-type-docker {{ background: #fed7d7; color: #742a2a; }}
        .relationship-type-code {{ background: #fed7e2; color: #702459; }}
        .relationship-type-terraform {{ background: #c6f6e5; color: #234e52; }}
        
        .relationship-source, .relationship-target {{
            font-weight: 600;
            color: var(--dark);
        }}
        
        .relationship-description {{
            color: #718096;
            font-size: 0.9rem;
        }}
        
        .protocol-badge {{
            display: inline-block;
            padding: 2px 6px;
            background: #edf2f7;
            color: #4a5568;
            border-radius: 3px;
            font-size: 0.8rem;
            font-weight: 500;
        }}
        
        .footer {{
            text-align: center;
            padding: 30px;
            color: #718096;
            font-size: 0.9rem;
            margin-top: 50px;
            border-top: 1px solid #e2e8f0;
        }}
        
        .timestamp {{
            background: white;
            padding: 15px;
            border-radius: 10px;
            display: inline-block;
            margin-top: 20px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.05);
        }}
        
        .search-box {{
            width: 100%;
            padding: 10px 15px;
            border: 2px solid #e2e8f0;
            border-radius: 8px;
            font-size: 14px;
            margin-bottom: 20px;
        }}
        
        .search-box:focus {{
            outline: none;
            border-color: var(--primary);
        }}
        
        .no-data {{
            text-align: center;
            padding: 40px;
            color: #a0aec0;
            font-style: italic;
        }}
        
        .diagram-controls {{
            display: flex;
            gap: 10px;
            margin-bottom: 15px;
            flex-wrap: wrap;
        }}
        
        .control-btn {{
            padding: 8px 15px;
            background: var(--light);
            border: 1px solid #e2e8f0;
            border-radius: 6px;
            cursor: pointer;
            font-size: 0.9rem;
            display: flex;
            align-items: center;
            gap: 5px;
        }}
        
        .control-btn:hover {{
            background: #e2e8f0;
        }}
        
        .mermaid {{
            width: 100%;
            min-height: 500px;
        }}
        
        @media (max-width: 768px) {{
            .header h1 {{
                font-size: 2rem;
            }}
            
            .nav-tabs {{
                flex-direction: column;
            }}
            
            .diagram-container {{
                min-height: 400px;
            }}
            
            .relationships-table {{
                display: block;
                overflow-x: auto;
            }}
            
            .diagram-controls {{
                flex-direction: column;
            }}
        }}
    </style>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css">
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
</head>
<body>
    <div class="container">
        <div class="header">
            <h1><i class="fas fa-architecture"></i> C4 Architecture Analysis Report</h1>
            <p>Comprehensive analysis of your software architecture from code, Docker, and Terraform configurations</p>
            <div class="timestamp">
                <i class="fas fa-clock"></i> Generated on: <span id="generation-date">{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</span>
            </div>
        </div>
        
        <div class="nav-tabs">
            <div class="tab active" onclick="showTab('overview')">Overview</div>
            <div class="tab" onclick="showTab('diagrams')">Diagrams</div>
            <div class="tab" onclick="showTab('code-analysis')">Code Analysis</div>
            <div class="tab" onclick="showTab('docker-analysis')">Docker Analysis</div>
            <div class="tab" onclick="showTab('terraform-analysis')">Terraform Analysis</div>
            <div class="tab" onclick="showTab('relationships')">Relationships</div>
            <div class="tab" onclick="showTab('export')">Export</div>
        </div>
        
        <div id="overview" class="tab-content active">
            <div class="section">
                <h2 class="section-title"><i class="fas fa-chart-bar"></i> Overview & Statistics</h2>
                
                <div class="stats-container">
                    <div class="stat-box">
                        <div class="stat-number" id="code-services">{code_stats['services']}</div>
                        <div class="stat-label">Code Services</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-number" id="docker-services">{docker_stats['services']}</div>
                        <div class="stat-label">Docker Services</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-number" id="terraform-resources">{terraform_stats['resources']}</div>
                        <div class="stat-label">Terraform Resources</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-number" id="total-relationships">{relationships_stats['total']}</div>
                        <div class="stat-label">Relationships</div>
                    </div>
                </div>
                
                <div class="analysis-summary">
                    <div class="summary-item">
                        <h4><i class="fas fa-code"></i> Code Analysis</h4>
                        <p>Analysis of source code structure, services, controllers, and dependencies.</p>
                        <div style="margin-top: 10px; font-size: 0.9rem;">
                            <span class="tech-tag" style="background: var(--primary); color: white; padding: 3px 8px; border-radius: 4px;" id="code-languages">
                                {', '.join(code_stats['languages']) if code_stats['languages'] else 'No languages detected'}
                            </span>
                        </div>
                    </div>
                    
                    <div class="summary-item">
                        <h4><i class="fab fa-docker"></i> Docker Analysis</h4>
                        <p>Analysis of Docker configurations, services, networks, and volumes.</p>
                        <div style="margin-top: 10px; font-size: 0.9rem;">
                            <span class="tech-tag" style="background: var(--primary); color: white; padding: 3px 8px; border-radius: 4px;" id="docker-images">
                                {docker_stats['images']} images
                            </span>
                        </div>
                    </div>
                    
                    <div class="summary-item">
                        <h4><i class="fas fa-cloud"></i> Terraform Analysis</h4>
                        <p>Analysis of infrastructure as code, resources, modules, and providers.</p>
                        <div style="margin-top: 10px; font-size: 0.9rem;">
                            <span class="tech-tag" style="background: var(--primary); color: white; padding: 3px 8px; border-radius: 4px;" id="terraform-providers">
                                {terraform_stats['providers']} providers
                            </span>
                        </div>
                    </div>
                </div>
            </div>
            
            <div class="section">
                <h2 class="section-title"><i class="fas fa-bolt"></i> Quick Actions</h2>
                <div style="display: flex; gap: 15px; flex-wrap: wrap;">
                    <button class="diagram-btn" onclick="showTab('diagrams')">
                        <i class="fas fa-project-diagram"></i> View Diagrams
                    </button>
                    <button class="diagram-btn" onclick="downloadReport()">
                        <i class="fas fa-download"></i> Download Report
                    </button>
                    <button class="diagram-btn" onclick="toggleAutoRefresh()">
                        <i class="fas fa-sync-alt"></i> Auto-refresh
                    </button>
                    <button class="diagram-btn" onclick="printReport()">
                        <i class="fas fa-print"></i> Print Report
                    </button>
                </div>
            </div>
        </div>
        
        <div id="diagrams" class="tab-content">
            <div class="section">
                <h2 class="section-title"><i class="fas fa-project-diagram"></i> C4 Diagrams</h2>
                
                <div class="diagram-selector">
                    <button class="diagram-btn active" onclick="showMermaidDiagram('context')">Context Level</button>
                    <button class="diagram-btn" onclick="showMermaidDiagram('container')">Container Level</button>
                    <button class="diagram-btn" onclick="showMermaidDiagram('component')">Component Level</button>
                    <button class="diagram-btn" onclick="showMermaidDiagram('code')">Code Level</button>
                </div>
                
                <div class="diagram-controls">
                    <button class="control-btn" onclick="zoomIn()">
                        <i class="fas fa-search-plus"></i> Zoom In
                    </button>
                    <button class="control-btn" onclick="zoomOut()">
                        <i class="fas fa-search-minus"></i> Zoom Out
                    </button>
                    <button class="control-btn" onclick="resetZoom()">
                        <i class="fas fa-sync-alt"></i> Reset Zoom
                    </button>
                    <button class="control-btn" onclick="downloadDiagram()">
                        <i class="fas fa-download"></i> Download Diagram
                    </button>
                    <button class="control-btn" onclick="toggleTheme()">
                        <i class="fas fa-moon"></i> Toggle Theme
                    </button>
                </div>
                
                <div class="diagram-container">
                    <div id="diagram-content">
                        <!-- Mermaid diagrams will be rendered here -->
                    </div>
                </div>
                
                <div id="diagram-info" style="margin-top: 15px; padding: 10px; background: #f7fafc; border-radius: 6px; font-size: 0.9rem;">
                    <i class="fas fa-info-circle"></i> Click and drag to pan, use mouse wheel to zoom
                </div>
            </div>
        </div>
        
        <div id="code-analysis" class="tab-content">
            <div class="section">
                <h2 class="section-title"><i class="fas fa-code"></i> Code Analysis Details</h2>
                <div id="code-details">
                    <div class="stats-container">
                        <div class="stat-box" style="background: linear-gradient(135deg, #4299e1 0%, #3182ce 100%);">
                            <div class="stat-number">{code_stats['services']}</div>
                            <div class="stat-label">Services</div>
                        </div>
                        <div class="stat-box" style="background: linear-gradient(135deg, #ed8936 0%, #dd6b20 100%);">
                            <div class="stat-number">{code_stats['controllers']}</div>
                            <div class="stat-label">Controllers</div>
                        </div>
                        <div class="stat-box" style="background: linear-gradient(135deg, #48bb78 0%, #38a169 100%);">
                            <div class="stat-number">{code_stats['repositories']}</div>
                            <div class="stat-label">Repositories</div>
                        </div>
                        <div class="stat-box" style="background: linear-gradient(135deg, #9f7aea 0%, #805ad5 100%);">
                            <div class="stat-number">{code_stats['endpoints']}</div>
                            <div class="stat-label">Endpoints</div>
                        </div>
                    </div>
                    
                    <div style="margin-top: 30px;">
                        <h3 style="margin-bottom: 15px; color: var(--dark);">Languages Detected</h3>
                        <div class="tech-grid">
                            {self._generate_language_icons(code_stats['languages'])}
                        </div>
                    </div>
                </div>
            </div>
        </div>
        
        <div id="docker-analysis" class="tab-content">
            <div class="section">
                <h2 class="section-title"><i class="fab fa-docker"></i> Docker Analysis Details</h2>
                <div id="docker-details">
                    <div class="stats-container">
                        <div class="stat-box" style="background: linear-gradient(135deg, #2496ed 0%, #1d7dc2 100%);">
                            <div class="stat-number">{docker_stats['services']}</div>
                            <div class="stat-label">Services</div>
                        </div>
                        <div class="stat-box" style="background: linear-gradient(135deg, #38a169 0%, #2f855a 100%);">
                            <div class="stat-number">{docker_stats['networks']}</div>
                            <div class="stat-label">Networks</div>
                        </div>
                        <div class="stat-box" style="background: linear-gradient(135deg, #ed8936 0%, #dd6b20 100%);">
                            <div class="stat-number">{docker_stats['volumes']}</div>
                            <div class="stat-label">Volumes</div>
                        </div>
                        <div class="stat-box" style="background: linear-gradient(135deg, #9f7aea 0%, #805ad5 100%);">
                            <div class="stat-number">{docker_stats['images']}</div>
                            <div class="stat-label">Images</div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
        
        <div id="terraform-analysis" class="tab-content">
            <div class="section">
                <h2 class="section-title"><i class="fas fa-cloud"></i> Terraform Analysis Details</h2>
                <div id="terraform-details">
                    <div class="stats-container">
                        <div class="stat-box" style="background: linear-gradient(135deg, #f56565 0%, #e53e3e 100%);">
                            <div class="stat-number">{terraform_stats['resources']}</div>
                            <div class="stat-label">Resources</div>
                        </div>
                        <div class="stat-box" style="background: linear-gradient(135deg, #4299e1 0%, #3182ce 100%);">
                            <div class="stat-number">{terraform_stats['modules']}</div>
                            <div class="stat-label">Modules</div>
                        </div>
                        <div class="stat-box" style="background: linear-gradient(135deg, #48bb78 0%, #38a169 100%);">
                            <div class="stat-number">{terraform_stats['providers']}</div>
                            <div class="stat-label">Providers</div>
                        </div>
                        <div class="stat-box" style="background: linear-gradient(135deg, #ed8936 0%, #dd6b20 100%);">
                            <div class="stat-number">{terraform_stats['variables']}</div>
                            <div class="stat-label">Variables</div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
        
        <div id="relationships" class="tab-content">
            <div class="section">
                <h2 class="section-title"><i class="fas fa-exchange-alt"></i> Relationships Analysis</h2>
                <div id="relationships-details">
                    <div class="stats-container">
                        <div class="stat-box" style="width: 300px; margin: 0 auto;">
                            <div class="stat-number">{relationships_stats['total']}</div>
                            <div class="stat-label">Total Relationships</div>
                        </div>
                    </div>
                    
                    <div style="margin-top: 30px;">
                        <h3 style="margin-bottom: 15px; color: var(--dark);">Relationship Types</h3>
                        <div class="tech-grid">
                            {self._generate_relationship_icons(relationships_stats['types'])}
                        </div>
                    </div>
                    
                    <div style="margin-top: 40px;">
                        <h3 style="margin-bottom: 15px; color: var(--dark);">All Relationships ({len(relationships)})</h3>
                        
                        <input type="text" class="search-box" id="relationship-search" 
                               placeholder="🔍 Search relationships by source, target, type, or description...">
                        
                        {self._generate_relationships_table(relationships) if relationships else '<div class="no-data">No relationships detected</div>'}
                    </div>
                </div>
            </div>
        </div>
        
        <div id="export" class="tab-content">
            <div class="section">
                <h2 class="section-title"><i class="fas fa-download"></i> Export Options</h2>
                
                <div class="tech-grid">
                    <div class="tech-card" onclick="exportFormat('plantuml')">
                        <div class="tech-icon">
                            <i class="fas fa-project-diagram"></i>
                        </div>
                        <div>PlantUML</div>
                        <small>.puml files</small>
                    </div>
                    
                    <div class="tech-card" onclick="exportFormat('mermaid')">
                        <div class="tech-icon">
                            <i class="fas fa-sitemap"></i>
                        </div>
                        <div>Mermaid.js</div>
                        <small>.mmd files</small>
                    </div>
                    
                    <div class="tech-card" onclick="exportFormat('json')">
                        <div class="tech-icon">
                            <i class="fas fa-file-code"></i>
                        </div>
                        <div>JSON Data</div>
                        <small>Structured data</small>
                    </div>
                    
                    <div class="tech-card" onclick="exportFormat('html')">
                        <div class="tech-icon">
                            <i class="fab fa-html5"></i>
                        </div>
                        <div>HTML Report</div>
                        <small>Full report</small>
                    </div>
                    
                    <div class="tech-card" onclick="exportFormat('png')">
                        <div class="tech-icon">
                            <i class="fas fa-image"></i>
                        </div>
                        <div>PNG Images</div>
                        <small>Diagram images</small>
                    </div>
                    
                    <div class="tech-card" onclick="exportFormat('csv')">
                        <div class="tech-icon">
                            <i class="fas fa-table"></i>
                        </div>
                        <div>CSV Data</div>
                        <small>Spreadsheet data</small>
                    </div>
                </div>
            </div>
        </div>
        
        <div class="footer">
            <p>Generated by C4 Diagram Generator v1.0 | <i class="fas fa-code-branch"></i> From Code to Architecture</p>
            <p style="margin-top: 10px; font-size: 0.8rem; color: #a0aec0;">
                This report is automatically generated from your project's source code, Docker, and Terraform configurations.
                Keep your architecture documentation always up-to-date!
            </p>
        </div>
    </div>

    <script>
        // Store Mermaid diagrams in a global variable
        const mermaidDiagrams = {json.dumps(mermaid_diagrams, ensure_ascii=False)};
        
        // Initialize Mermaid
        mermaid.initialize({{
            startOnLoad: false,
            theme: 'default',
            flowchart: {{
                useMaxWidth: true,
                htmlLabels: true
            }},
            securityLevel: 'loose'
        }});
        
        // Set generation date
        document.getElementById('generation-date').textContent = new Date().toLocaleString();
        
        // Tab navigation
        function showTab(tabName) {{
            // Update tab buttons
            document.querySelectorAll('.tab').forEach(tab => {{
                tab.classList.remove('active');
                if (tab.textContent.toLowerCase().includes(tabName)) {{
                    tab.classList.add('active');
                }}
            }});
            
            // Update tab content
            document.querySelectorAll('.tab-content').forEach(content => {{
                content.classList.remove('active');
            }});
            document.getElementById(tabName).classList.add('active');
            
            // If showing diagrams tab, load the first diagram
            if (tabName === 'diagrams') {{
                showMermaidDiagram('context');
            }}
            
            // Initialize search for relationships tab
            if (tabName === 'relationships') {{
                initRelationshipSearch();
            }}
            
            // Update URL hash
            window.location.hash = tabName;
        }}
        
        // Show Mermaid diagram
        function showMermaidDiagram(level) {{
            // Update diagram buttons
            document.querySelectorAll('.diagram-btn').forEach(btn => {{
                btn.classList.remove('active');
                if (btn.textContent.toLowerCase().includes(level)) {{
                    btn.classList.add('active');
                }}
            }});
            
            const diagramContent = document.getElementById('diagram-content');
            
            if (mermaidDiagrams && mermaidDiagrams[level]) {{
                diagramContent.innerHTML = `<div class="mermaid">${{mermaidDiagrams[level]}}</div>`;
                
                // Reinitialize Mermaid for the new content
                mermaid.init(undefined, diagramContent.querySelectorAll('.mermaid')).then(() => {{
                    // Add zoom and pan functionality
                    setupDiagramInteractivity();
                }});
            }} else {{
                diagramContent.innerHTML = `
                    <div class="no-data">
                        <i class="fas fa-exclamation-triangle" style="font-size: 3rem; margin-bottom: 20px;"></i>
                        <h3>Diagram not available</h3>
                        <p>No diagram generated for ${{level}} level.</p>
                    </div>
                `;
            }}
        }}
        
        // Diagram interactivity
        let currentZoom = 1;
        const diagramContainer = document.querySelector('.diagram-container');
        
        function setupDiagramInteractivity() {{
            const svg = diagramContainer.querySelector('svg');
            if (svg) {{
                svg.style.transformOrigin = 'top left';
                svg.style.transform = `scale(${{currentZoom}})`;
                
                // Make SVG draggable for panning
                let isDragging = false;
                let startX, startY, translateX = 0, translateY = 0;
                
                svg.addEventListener('mousedown', (e) => {{
                    isDragging = true;
                    startX = e.clientX - translateX;
                    startY = e.clientY - translateY;
                    svg.style.cursor = 'grabbing';
                }});
                
                document.addEventListener('mousemove', (e) => {{
                    if (!isDragging) return;
                    e.preventDefault();
                    translateX = e.clientX - startX;
                    translateY = e.clientY - startY;
                    svg.style.transform = `translate(${{translateX}}px, ${{translateY}}px) scale(${{currentZoom}})`;
                }});
                
                document.addEventListener('mouseup', () => {{
                    isDragging = false;
                    svg.style.cursor = 'grab';
                }});
                
                // Zoom with mouse wheel
                diagramContainer.addEventListener('wheel', (e) => {{
                    e.preventDefault();
                    const delta = e.deltaY > 0 ? -0.1 : 0.1;
                    currentZoom = Math.max(0.5, Math.min(3, currentZoom + delta));
                    svg.style.transform = `translate(${{translateX}}px, ${{translateY}}px) scale(${{currentZoom}})`;
                }});
            }}
        }}
        
        function zoomIn() {{
            currentZoom = Math.min(3, currentZoom + 0.1);
            updateZoom();
        }}
        
        function zoomOut() {{
            currentZoom = Math.max(0.5, currentZoom - 0.1);
            updateZoom();
        }}
        
        function resetZoom() {{
            currentZoom = 1;
            updateZoom();
        }}
        
        function updateZoom() {{
            const svg = diagramContainer.querySelector('svg');
            if (svg) {{
                svg.style.transform = `scale(${{currentZoom}})`;
            }}
        }}
        
        function toggleTheme() {{
            const themes = ['default', 'dark', 'forest', 'neutral'];
            const currentTheme = mermaid.mermaidAPI.getConfig().theme;
            const currentIndex = themes.indexOf(currentTheme);
            const nextTheme = themes[(currentIndex + 1) % themes.length];
            
            mermaid.initialize({{
                ...mermaid.mermaidAPI.getConfig(),
                theme: nextTheme
            }});
            
            // Re-render current diagram
            const activeButton = document.querySelector('.diagram-btn.active');
            if (activeButton) {{
                const level = activeButton.textContent.toLowerCase().split(' ')[0];
                showMermaidDiagram(level);
            }}
        }}
        
        function downloadDiagram() {{
            const svg = diagramContainer.querySelector('svg');
            if (!svg) {{
                alert('No diagram to download');
                return;
            }}
            
            const serializer = new XMLSerializer();
            const source = serializer.serializeToString(svg);
            const canvas = document.createElement('canvas');
            const ctx = canvas.getContext('2d');
            const img = new Image();
            
            img.onload = function() {{
                canvas.width = img.width;
                canvas.height = img.height;
                ctx.drawImage(img, 0, 0);
                
                const a = document.createElement('a');
                a.download = 'c4-diagram.png';
                a.href = canvas.toDataURL('image/png');
                a.click();
            }};
            
            img.src = 'data:image/svg+xml;base64,' + btoa(unescape(encodeURIComponent(source)));
        }}
        
        // Relationship search functionality
        function initRelationshipSearch() {{
            const searchBox = document.getElementById('relationship-search');
            if (!searchBox) return;
            
            searchBox.addEventListener('input', function(e) {{
                const searchTerm = e.target.value.toLowerCase();
                const rows = document.querySelectorAll('.relationships-table tbody tr');
                
                rows.forEach(row => {{
                    const text = row.textContent.toLowerCase();
                    if (text.includes(searchTerm)) {{
                        row.style.display = '';
                    }} else {{
                        row.style.display = 'none';
                    }}
                }});
            }});
        }}
        
        // Check URL hash on load
        window.addEventListener('load', function() {{
            const hash = window.location.hash.substring(1);
            if (hash) {{
                showTab(hash);
            }} else {{
                // Show first diagram on load
                showMermaidDiagram('context');
            }}
        }});
        
        // Export functions
        function exportFormat(format) {{
            alert(`Exporting as ${{format.toUpperCase()}}...\\n\\nIn the actual implementation, this would generate and download ${{format}} files.`);
        }}
        
        function downloadReport() {{
            const element = document.createElement('a');
            const content = document.documentElement.outerHTML;
            const blob = new Blob([content], {{ type: 'text/html' }});
            element.href = URL.createObjectURL(blob);
            element.download = 'c4-architecture-report.html';
            document.body.appendChild(element);
            element.click();
            document.body.removeChild(element);
        }}
        
        function printReport() {{
            window.print();
        }}
        
        let autoRefreshInterval = null;
        function toggleAutoRefresh() {{
            if (autoRefreshInterval) {{
                clearInterval(autoRefreshInterval);
                autoRefreshInterval = null;
                alert('Auto-refresh disabled');
            }} else {{
                autoRefreshInterval = setInterval(() => {{
                    alert('Auto-refresh: Checking for updates...');
                }}, 30000); // Every 30 seconds
                alert('Auto-refresh enabled (checks every 30 seconds)');
            }}
        }}
        
        // Helper function to get relationship type class
        function getRelationshipTypeClass(type) {{
            const typeLower = type.toLowerCase();
            if (typeLower.includes('http')) return 'relationship-type-http';
            if (typeLower.includes('database')) return 'relationship-type-database';
            if (typeLower.includes('message')) return 'relationship-type-message';
            if (typeLower.includes('docker')) return 'relationship-type-docker';
            if (typeLower.includes('code')) return 'relationship-type-code';
            if (typeLower.includes('terraform')) return 'relationship-type-terraform';
            return 'relationship-type-http'; // default
        }}
    </script>
</body>
</html>'''
        
        return html
    def _generate_relationships_table(self, relationships: List[Dict[str, Any]]) -> str:
        """Generate HTML table for relationships"""
        if not relationships:
            return '<div class="no-data">No relationships detected</div>'
        
        table_html = '''
        <div style="overflow-x: auto;">
            <table class="relationships-table">
                <thead>
                    <tr>
                        <th>Source</th>
                        <th>Target</th>
                        <th>Type</th>
                        <th>Description</th>
                        <th>Protocol</th>
                        <th>Source Type</th>
                        <th>Target Type</th>
                    </tr>
                </thead>
                <tbody>
        '''
        
        for rel in relationships:
            source = rel.get('source', 'Unknown')
            target = rel.get('target', 'Unknown')
            rel_type = rel.get('type', 'Unknown')
            description = rel.get('description', '')
            protocol = rel.get('protocol', '')
            source_type = rel.get('source_type', '')
            target_type = rel.get('target_type', '')
            
            # Determine CSS class based on relationship type
            type_class = self._get_relationship_type_class(rel_type)
            
            table_html += f'''
                <tr>
                    <td><span class="relationship-source">{source}</span></td>
                    <td><span class="relationship-target">{target}</span></td>
                    <td><span class="relationship-type {type_class}">{rel_type}</span></td>
                    <td><span class="relationship-description">{description}</span></td>
                    <td><span class="protocol-badge">{protocol}</span></td>
                    <td><span class="protocol-badge">{source_type}</span></td>
                    <td><span class="protocol-badge">{target_type}</span></td>
                </tr>
            '''
        
        table_html += '''
                </tbody>
            </table>
        </div>
        '''
        
        return table_html
    
    def _get_relationship_type_class(self, rel_type: str) -> str:
        """Get CSS class for relationship type"""
        rel_type_lower = rel_type.lower()
        
        if 'http' in rel_type_lower:
            return 'relationship-type-http'
        elif 'database' in rel_type_lower:
            return 'relationship-type-database'
        elif 'message' in rel_type_lower or 'messaging' in rel_type_lower:
            return 'relationship-type-message'
        elif 'docker' in rel_type_lower:
            return 'relationship-type-docker'
        elif 'code' in rel_type_lower:
            return 'relationship-type-code'
        elif 'terraform' in rel_type_lower:
            return 'relationship-type-terraform'
        elif 'dependency' in rel_type_lower:
            return 'relationship-type-code'
        elif 'network' in rel_type_lower:
            return 'relationship-type-terraform'
        else:
            return 'relationship-type-http'  # default
        
        
    def _generate_language_icons(self, languages: List[str]) -> str:
        """Generate HTML for language icons"""
        icons_html = []
        for lang in languages:
            icon = self._get_language_icon(lang)
            icons_html.append(f'''
                <div class="tech-card">
                    <div class="tech-icon">
                        {icon}
                    </div>
                    <div>{lang.capitalize()}</div>
                </div>
            ''')
        return '\n'.join(icons_html)

    def _generate_relationship_icons(self, relationship_types: List[str]) -> str:
        """Generate HTML for relationship type icons"""
        icons_html = []
        for rel_type in relationship_types:
            icon = self._get_relationship_icon(rel_type)
            type_class = self._get_relationship_type_class(rel_type)
            
            icons_html.append(f'''
                <div class="tech-card">
                    <div class="tech-icon">
                        {icon}
                    </div>
                    <div>{rel_type.capitalize()}</div>
                    <div><small><span class="relationship-type {type_class}" style="margin-top: 5px;">{rel_type}</span></small></div>
                </div>
            ''')
        return '\n'.join(icons_html)    

    
    def _get_language_icon(self, lang: str) -> str:
        """Get icon for programming language"""
        icons = {
            'python': '<i class="fab fa-python"></i>',
            'java': '<i class="fab fa-java"></i>',
            'javascript': '<i class="fab fa-js"></i>',
            'typescript': '<i class="fas fa-code"></i>',
            'go': '<i class="fab fa-golang"></i>',
            'csharp': '<i class="fas fa-copyright"></i>',
        }
        return icons.get(lang.lower(), '<i class="fas fa-code"></i>')
    
    def _get_relationship_icon(self, rel_type: str) -> str:
        """Get icon for relationship type"""
        rel_type_lower = rel_type.lower()
        
        if 'http' in rel_type_lower:
            return '<i class="fas fa-exchange-alt"></i>'
        elif 'database' in rel_type_lower:
            return '<i class="fas fa-database"></i>'
        elif 'message' in rel_type_lower or 'messaging' in rel_type_lower:
            return '<i class="fas fa-envelope"></i>'
        elif 'docker' in rel_type_lower:
            return '<i class="fab fa-docker"></i>'
        elif 'code' in rel_type_lower:
            return '<i class="fas fa-code"></i>'
        elif 'terraform' in rel_type_lower:
            return '<i class="fas fa-cloud"></i>'
        elif 'dependency' in rel_type_lower:
            return '<i class="fas fa-link"></i>'
        elif 'network' in rel_type_lower:
            return '<i class="fas fa-network-wired"></i>'
        else:
            return '<i class="fas fa-arrow-right"></i>'