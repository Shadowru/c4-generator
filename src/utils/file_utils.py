import os
import json
import yaml
import shutil
import hashlib
import chardet
from pathlib import Path
from typing import Dict, List, Any, Optional, Union
import logging

logger = logging.getLogger(__name__)

class FileUtils:
    """Utility class for file operations"""
    
    @staticmethod
    def read_file(file_path: Union[str, Path], encoding: str = 'utf-8', 
                  errors: str = 'strict') -> str:
        """Read file content with encoding detection"""
        path = Path(file_path)
        
        if encoding == 'auto':
            # Detect encoding
            with open(path, 'rb') as f:
                raw_data = f.read()
                result = chardet.detect(raw_data)
                detected_encoding = result['encoding'] if result['encoding'] else 'utf-8'
            
            # Try to read with detected encoding
            try:
                return raw_data.decode(detected_encoding, errors=errors)
            except:
                # Fall back to utf-8 with errors handling
                return raw_data.decode('utf-8', errors=errors)
        else:
            try:
                with open(path, 'r', encoding=encoding, errors=errors) as f:
                    return f.read()
            except UnicodeDecodeError as e:
                logger.warning(f"Failed to read {path} with encoding {encoding}: {e}")
                # Fallback to binary read with encoding detection
                with open(path, 'rb') as f:
                    raw_data = f.read()
                    result = chardet.detect(raw_data)
                    detected_encoding = result['encoding'] if result['encoding'] else 'utf-8'
                try:
                    return raw_data.decode(detected_encoding, errors=errors)
                except:
                    return raw_data.decode('utf-8', errors='ignore')
    
    @staticmethod
    def write_file(file_path: Union[str, Path], content: str, encoding: str = 'utf-8') -> Path:
        """Write content to file, creating directories if needed"""
        path = Path(file_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            with open(path, 'w', encoding=encoding) as f:
                f.write(content)
            logger.debug(f"File written: {path}")
            return path
        except Exception as e:
            logger.error(f"Error writing file {file_path}: {e}")
            raise
    
    @staticmethod
    def read_yaml(file_path: Union[str, Path]) -> Dict[str, Any]:
        """Read YAML file"""
        content = FileUtils.read_file(file_path)
        return yaml.safe_load(content)
    
    @staticmethod
    def write_yaml(file_path: Union[str, Path], data: Dict[str, Any]) -> Path:
        """Write data to YAML file"""
        content = yaml.dump(data, default_flow_style=False, sort_keys=False)
        return FileUtils.write_file(file_path, content)
    
    @staticmethod
    def read_json(file_path: Union[str, Path]) -> Dict[str, Any]:
        """Read JSON file"""
        content = FileUtils.read_file(file_path)
        return json.loads(content)
    
    @staticmethod
    def write_json(file_path: Union[str, Path], data: Dict[str, Any], indent: int = 2) -> Path:
        """Write data to JSON file"""
        content = json.dumps(data, indent=indent, ensure_ascii=False)
        return FileUtils.write_file(file_path, content)
    
    @staticmethod
    def find_files(
        directory: Union[str, Path],
        patterns: List[str],
        recursive: bool = True,
        exclude_patterns: Optional[List[str]] = None
    ) -> List[Path]:
        """Find files matching patterns"""
        directory = Path(directory)
        files = []
        
        for pattern in patterns:
            if recursive:
                found_files = list(directory.rglob(pattern))
            else:
                found_files = list(directory.glob(pattern))
            
            # Filter out excluded patterns
            if exclude_patterns:
                filtered_files = []
                for file in found_files:
                    if not any(exclude in str(file) for exclude in exclude_patterns):
                        filtered_files.append(file)
                found_files = filtered_files
            
            files.extend(found_files)
        
        # Remove duplicates
        files = list(set(files))
        files.sort()
        
        return files
    
    @staticmethod
    def get_file_hash(file_path: Union[str, Path], algorithm: str = 'sha256') -> str:
        """Calculate file hash"""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        hasher = hashlib.new(algorithm)
        with open(path, 'rb') as f:
            # Read in chunks for large files
            for chunk in iter(lambda: f.read(4096), b""):
                hasher.update(chunk)
        
        return hasher.hexdigest()
    
    @staticmethod
    def copy_file(
        source: Union[str, Path],
        destination: Union[str, Path],
        overwrite: bool = False
    ) -> Path:
        """Copy file to destination"""
        src = Path(source)
        dst = Path(destination)
        
        if not src.exists():
            raise FileNotFoundError(f"Source file not found: {source}")
        
        if dst.exists() and not overwrite:
            raise FileExistsError(f"Destination file already exists: {destination}")
        
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        
        return dst
    
    @staticmethod
    def ensure_directory(directory: Union[str, Path]) -> Path:
        """Ensure directory exists"""
        path = Path(directory)
        path.mkdir(parents=True, exist_ok=True)
        return path
    
    @staticmethod
    def clean_directory(directory: Union[str, Path], patterns: List[str] = None) -> None:
        """Clean directory by removing files matching patterns"""
        dir_path = Path(directory)
        
        if not dir_path.exists():
            return
        
        if patterns:
            for pattern in patterns:
                for file in dir_path.rglob(pattern):
                    if file.is_file():
                        file.unlink()
        else:
            # Remove all files in directory
            for item in dir_path.iterdir():
                if item.is_file():
                    item.unlink()
                elif item.is_dir():
                    shutil.rmtree(item)
    
    @staticmethod
    def get_file_info(file_path: Union[str, Path]) -> Dict[str, Any]:
        """Get file information"""
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        stat = path.stat()
        
        return {
            'path': str(path),
            'name': path.name,
            'stem': path.stem,
            'suffix': path.suffix,
            'size': stat.st_size,
            'created': stat.st_ctime,
            'modified': stat.st_mtime,
            'is_file': path.is_file(),
            'is_dir': path.is_dir(),
            'parent': str(path.parent)
        }
    
    @staticmethod
    def find_line_matches(
        file_path: Union[str, Path],
        pattern: str,
        encoding: str = 'utf-8'
    ) -> List[Dict[str, Any]]:
        """Find lines matching pattern in file"""
        path = Path(file_path)
        matches = []
        
        if not path.exists():
            return matches
        
        try:
            with open(path, 'r', encoding=encoding) as f:
                for line_num, line in enumerate(f, 1):
                    if pattern in line:
                        matches.append({
                            'line_number': line_num,
                            'line': line.strip(),
                            'file': str(path)
                        })
        except Exception as e:
            logger.error(f"Error searching in file {file_path}: {e}")
        
        return matches
    
    @staticmethod
    def backup_file(
        file_path: Union[str, Path],
        backup_suffix: str = '.bak',
        max_backups: int = 5
    ) -> Optional[Path]:
        """Create backup of file"""
        path = Path(file_path)
        
        if not path.exists():
            return None
        
        # Create backup directory
        backup_dir = path.parent / '.backups'
        backup_dir.mkdir(exist_ok=True)
        
        # Generate backup filename with timestamp
        from datetime import datetime
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_name = f"{path.stem}_{timestamp}{backup_suffix}"
        backup_path = backup_dir / backup_name
        
        # Copy file
        shutil.copy2(path, backup_path)
        
        # Clean old backups if exceeding max_backups
        backups = sorted(backup_dir.glob(f"*{backup_suffix}"), key=os.path.getmtime)
        while len(backups) > max_backups:
            old_backup = backups.pop(0)
            old_backup.unlink()
        
        return backup_path
    
    @staticmethod
    def merge_yaml_files(
        source_files: List[Union[str, Path]],
        output_file: Union[str, Path],
        merge_strategy: str = 'deep'
    ) -> Path:
        """Merge multiple YAML files into one"""
        merged_data = {}
        
        for file_path in source_files:
            if Path(file_path).exists():
                data = FileUtils.read_yaml(file_path)
                if merge_strategy == 'deep':
                    merged_data = FileUtils._deep_merge(merged_data, data)
                else:
                    merged_data.update(data)
        
        return FileUtils.write_yaml(output_file, merged_data)
    
    @staticmethod
    def _deep_merge(base: Dict, override: Dict) -> Dict:
        """Deep merge two dictionaries"""
        result = base.copy()
        
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = FileUtils._deep_merge(result[key], value)
            else:
                result[key] = value
        
        return result