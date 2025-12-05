#!/usr/bin/env python3
"""
C4 Diagram Generator - Main Entry Point
"""

import argparse
import logging
import sys
from pathlib import Path
from typing import Dict, Any, List

from .analyzers.code_analyzer import CodeAnalyzer
from .analyzers.docker_analyzer import DockerAnalyzer
from .analyzers.terraform_analyzer import TerraformAnalyzer
from .analyzers.relationship_detector import RelationshipDetector
from .models.diagram_builder import DiagramBuilder
from .renderers.plantuml_renderer import PlantUMLRenderer
from .renderers.mermaid_renderer import MermaidRenderer
from .renderers.html_renderer import HTMLRenderer
from .utils.config_loader import ConfigLoader
from .utils.file_utils import FileUtils

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class C4Generator:
    def __init__(self, config_path: str = None, project_root: str = "."):
        """Initialize C4 Generator"""
        self.config = ConfigLoader.load(config_path)
        self.project_root = Path(project_root).resolve()
        self.file_utils = FileUtils()
        
        # Initialize analyzers
        self.code_analyzer = CodeAnalyzer(self.config['c4_generator'])
        self.docker_analyzer = DockerAnalyzer(self.config['c4_generator'])
        self.terraform_analyzer = TerraformAnalyzer(self.config['c4_generator'])
        self.relationship_detector = RelationshipDetector(self.config['c4_generator'])
        
        # Initialize renderers
        self.plantuml_renderer = PlantUMLRenderer(self.config)
        self.mermaid_renderer = MermaidRenderer(self.config)
        self.html_renderer = HTMLRenderer(self.config)
        
        # Initialize diagram builder
        self.diagram_builder = DiagramBuilder(self.config)
        
        self.analysis_results = {}
        
    def analyze_project(self) -> Dict[str, Any]:
        """Analyze all project sources"""
        logger.info(f"Analyzing project at {self.project_root}")
        
        results = {
            "code": {},
            "docker": {},
            "terraform": {},
            "relationships": []
        }
        
        # Analyze code
        if self.config['sources']['code']['enabled']:
            logger.info("Analyzing source code...")
            results["code"] = self.code_analyzer.analyze(self.project_root)
        
        # Analyze Docker
        if self.config['sources']['docker']['enabled']:
            logger.info("Analyzing Docker configurations...")
            results["docker"] = self.docker_analyzer.analyze(self.project_root)
        
        # Analyze Terraform
        if self.config['sources']['terraform']['enabled']:
            logger.info("Analyzing Terraform configurations...")
            results["terraform"] = self.terraform_analyzer.analyze(self.project_root)
        
        # Detect relationships
        logger.info("Detecting relationships...")
        results["relationships"] = self.relationship_detector.detect(
            results["code"],
            results["docker"],
            results["terraform"]
        )
        
        self.analysis_results = results
        return results
    
    def generate_diagrams(self, levels: List[str] = None) -> Dict[str, Path]:
        """Generate C4 diagrams at specified levels"""
        if not self.analysis_results:
            self.analyze_project()
        
        if levels is None:
            levels = ["context", "container", "component", "code"]
        
        logger.info(f"Generating diagrams for levels: {levels}")
        
        # Build C4 models
        c4_models = self.diagram_builder.build_models(self.analysis_results)
        
        output_files = {}
        output_dir = Path(self.config['output']['directory'])
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate diagrams for each level
        for level in levels:
            if level not in c4_models:
                logger.warning(f"Level {level} not found in models")
                continue
            
            model = c4_models[level]
            
            # Generate PlantUML
            if "plantuml" in self.config['output']['formats']:
                plantuml_content = self.plantuml_renderer.render(model, level)
                plantuml_file = output_dir / f"{level}_diagram.puml"
                self.file_utils.write_file(plantuml_file, plantuml_content)
                output_files[f"{level}_plantuml"] = plantuml_file
                logger.info(f"Generated PlantUML diagram: {plantuml_file}")
            
            # Generate Mermaid
            if "mermaid" in self.config['output']['formats']:
                mermaid_content = self.mermaid_renderer.render(model, level)
                mermaid_file = output_dir / f"{level}_diagram.mmd"
                self.file_utils.write_file(mermaid_file, mermaid_content)
                output_files[f"{level}_mermaid"] = mermaid_file
                logger.info(f"Generated Mermaid diagram: {mermaid_file}")
            
            # Generate HTML
            if "html" in self.config['output']['formats']:
                html_content = self.html_renderer.render(model, level)
                html_file = output_dir / f"{level}_diagram.html"
                self.file_utils.write_file(html_file, html_content)
                output_files[f"{level}_html"] = html_file
                logger.info(f"Generated HTML diagram: {html_file}")
        
        return output_files
    
    def generate_report(self) -> Path:
        """Generate comprehensive HTML report"""
        logger.info("Generating HTML report...")
        
        if not self.analysis_results:
            self.analyze_project()
        
        # Build C4 models and generate diagrams
        c4_models = self.diagram_builder.build_models(self.analysis_results)
        
        # Generate diagrams in different formats
        diagrams = {}
        for level in ["context", "container", "component"]:
            if level in c4_models:
                diagrams[level] = {
                    "plantuml": self.plantuml_renderer.render(c4_models[level], level),
                    "mermaid": self.mermaid_renderer.render(c4_models[level], level)
                }
        
        # Generate HTML report
        report_content = self.html_renderer.render_report(
            self.analysis_results,
            diagrams
        )
        
        output_dir = Path(self.config['output']['directory'])
        report_file = output_dir / "architecture_report.html"
        self.file_utils.write_file(report_file, report_content)
        
        logger.info(f"Generated report: {report_file}")
        
        # Also save individual diagram files
        for level, formats in diagrams.items():
            if "plantuml" in formats:
                plantuml_file = output_dir / f"{level}_diagram.puml"
                self.file_utils.write_file(plantuml_file, formats["plantuml"])
            
            if "mermaid" in formats:
                mermaid_file = output_dir / f"{level}_diagram.mmd"
                self.file_utils.write_file(mermaid_file, formats["mermaid"])
        
        return report_file
    
    def watch_and_generate(self) -> None:
        """Watch for changes and regenerate diagrams"""
        logger.info("Starting watch mode...")
        
        import time
        from watchdog.observers import Observer
        from watchdog.events import FileSystemEventHandler
        
        class ChangeHandler(FileSystemEventHandler):
            def __init__(self, generator):
                self.generator = generator
                self.last_generation = time.time()
            
            def on_modified(self, event):
                if not event.is_directory:
                    current_time = time.time()
                    # Debounce: regenerate at most once every 5 seconds
                    if current_time - self.last_generation > 5:
                        logger.info(f"File changed: {event.src_path}. Regenerating diagrams...")
                        try:
                            self.generator.analyze_project()
                            self.generator.generate_diagrams()
                            self.last_generation = current_time
                        except Exception as e:
                            logger.error(f"Error regenerating diagrams: {e}")
        
        event_handler = ChangeHandler(self)
        observer = Observer()
        
        # Watch relevant directories
        watch_paths = []
        if self.config['sources']['code']['enabled']:
            for dir_pattern in self.config['sources']['code']['directories']:
                watch_paths.extend(self.project_root.glob(dir_pattern))
        
        for path in watch_paths:
            if path.exists():
                observer.schedule(event_handler, str(path), recursive=True)
        
        observer.start()
        
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            observer.stop()
        
        observer.join()

def main():
    parser = argparse.ArgumentParser(description="C4 Diagram Generator")
    parser.add_argument("project_root", nargs="?", default=".", 
                       help="Project root directory")
    parser.add_argument("--config", "-c", help="Path to config file")
    parser.add_argument("--levels", "-l", nargs="+", 
                       choices=["context", "container", "component", "code"],
                       help="C4 levels to generate")
    parser.add_argument("--watch", "-w", action="store_true",
                       help="Watch for changes and regenerate")
    parser.add_argument("--report", "-r", action="store_true",
                       help="Generate HTML report")
    parser.add_argument("--export", "-e", choices=["plantuml", "mermaid", "html", "all"],
                       default="all", help="Export formats")
    
    args = parser.parse_args()
    
    # Create generator
    generator = C4Generator(args.config, args.project_root)
    
    # Update config based on arguments
    if args.export != "all":
        generator.config['output']['formats'] = [args.export]
    
    if args.watch:
        # Initial generation
        generator.analyze_project()
        generator.generate_diagrams(args.levels)
        # Start watching
        generator.watch_and_generate()
    elif args.report:
        generator.analyze_project()
        generator.generate_report()
    else:
        generator.analyze_project()
        generator.generate_diagrams(args.levels)

if __name__ == "__main__":
    main()