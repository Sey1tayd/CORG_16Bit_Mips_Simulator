"""
Views for cpu_sim app
"""
import os
from django.shortcuts import render
from django.http import JsonResponse
from pathlib import Path


def index(request):
    """Main CPU simulator page"""
    return render(request, 'cpu_sim/index.html')


def list_examples(request):
    """List available example files"""
    examples_dir = Path(__file__).resolve().parent.parent / 'examples'
    examples = []
    
    if examples_dir.exists():
        for file_path in examples_dir.glob('*.asm'):
            examples.append({
                'name': file_path.name,
                'filename': file_path.stem,
            })
    
    return JsonResponse({'examples': sorted(examples, key=lambda x: x['name'])})


def load_example(request, filename):
    """Load example file content"""
    examples_dir = Path(__file__).resolve().parent.parent / 'examples'
    file_path = examples_dir / f'{filename}.asm'
    
    if file_path.exists() and file_path.suffix == '.asm':
        try:
            content = file_path.read_text(encoding='utf-8')
            return JsonResponse({
                'success': True,
                'content': content,
                'filename': filename
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)
    else:
        return JsonResponse({
            'success': False,
            'error': 'File not found'
        }, status=404)

