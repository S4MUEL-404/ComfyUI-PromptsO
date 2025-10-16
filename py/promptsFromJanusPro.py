"""
S4 Custom Prompts from Janus Pro Node  
Author: S4MUEL
GitHub: https://github.com/S4MUEL-404/ComfyUI-S4API

Generate prompts from images using local Janus-Pro models with dynamic model path detection.
"""

import os
import io
import json
import hashlib
import folder_paths
import subprocess
import sys
from typing import Optional, Dict, List
from PIL import Image
import torch
import numpy as np
from ..s4_logger import S4APILogger, log_api_start, log_api_success, log_cache_hit, log_cache_miss, log_processing_step


class S4PromptsFromJanusPro:
    """
    Generate text prompts from images using local Janus-Pro models (offline inference).
    """

    # Global model cache to avoid reloading
    _GLOBAL_MODEL_CACHE = {}
    _GLOBAL_PROCESSOR_CACHE = {}

    def __init__(self):
        # Ensure cache directory exists
        self.cache_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "cache")
        os.makedirs(self.cache_dir, exist_ok=True)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": (
                    "IMAGE", 
                    {
                        "tooltip": "Input image for prompt generation"
                    }
                ),
                "model_variant": (
                    ["Janus-Pro-1B", "Janus-Pro-7B"], 
                    {
                        "default": "Janus-Pro-1B",
                        "tooltip": "Choose Janus-Pro model variant"
                    }
                ),
                "system_prompt": (
                    "STRING", 
                    {
                        "default": "Describe this image in detail, focusing on the visual elements, composition, and style.", 
                        "multiline": True,
                        "tooltip": "System prompt to guide the analysis"
                    }
                ),
                "max_tokens": (
                    "INT", 
                    {
                        "default": 768, 
                        "min": 1, 
                        "max": 4096,
                        "tooltip": "Maximum tokens to generate"
                    }
                ),
                "temperature": (
                    "FLOAT", 
                    {
                        "default": 0.6, 
                        "min": 0.0, 
                        "max": 2.0, 
                        "step": 0.1,
                        "tooltip": "Sampling temperature for creativity"
                    }
                ),
                "seed": (
                    "INT", 
                    {
                        "default": 0, 
                        "min": 0, 
                        "max": 0xffffffffffffffff,
                        "step": 1,
                        "display": "number",
                        "control_after_generate": True,
                        "tooltip": "Random seed for reproducible results"
                    }
                ),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("generated_prompts",)
    FUNCTION = "analyze_image"
    CATEGORY = "💀PromptsO"
    DESCRIPTION = "Generate text prompts from images using local Janus-Pro models with dynamic model path detection."
    
    
    def check_dependencies(self) -> Dict[str, any]:
        """Check if required dependencies are installed with version info"""
        dependencies = {
            'janus': {'installed': False, 'version': None, 'error': None},
            'transformers': {'installed': False, 'version': None, 'error': None},
            'torch': {'installed': False, 'version': None, 'error': None},
            'PIL': {'installed': False, 'version': None, 'error': None}
        }
        
        # Check janus
        try:
            from janus.models import MultiModalityCausalLM, VLChatProcessor
            import janus
            dependencies['janus']['installed'] = True
            dependencies['janus']['version'] = getattr(janus, '__version__', 'unknown')
        except ImportError as e:
            dependencies['janus']['error'] = str(e)
        except Exception as e:
            dependencies['janus']['error'] = f"Import error: {str(e)}"
        
        # Check transformers
        try:
            import transformers
            dependencies['transformers']['installed'] = True
            dependencies['transformers']['version'] = transformers.__version__
        except ImportError as e:
            dependencies['transformers']['error'] = str(e)
        
        # Check torch
        try:
            import torch
            dependencies['torch']['installed'] = True
            dependencies['torch']['version'] = torch.__version__
        except ImportError as e:
            dependencies['torch']['error'] = str(e)
        
        # Check PIL
        try:
            from PIL import Image
            import PIL
            dependencies['PIL']['installed'] = True
            dependencies['PIL']['version'] = PIL.__version__
        except ImportError as e:
            dependencies['PIL']['error'] = str(e)
        
        return dependencies
    
    def install_janus_dependency(self) -> bool:
        """Attempt to install janus dependency"""
        try:
            S4APILogger.info("JanusDependency", "Installing janus library...")
            
            # Use the same Python executable that's running ComfyUI
            result = subprocess.run([
                sys.executable, "-m", "pip", "install", 
                "git+https://github.com/deepseek-ai/Janus.git"
            ], capture_output=True, text=True, timeout=300)
            
            if result.returncode == 0:
                S4APILogger.info("JanusDependency", "Janus library installed successfully")
                return True
            else:
                S4APILogger.error("JanusDependency", f"Installation failed: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            S4APILogger.error("JanusDependency", "Installation timeout (5 minutes)")
            return False
        except Exception as e:
            S4APILogger.error("JanusDependency", f"Installation error: {str(e)}")
            return False
    
    def find_all_model_paths(self) -> List[str]:
        """Find all possible model directory paths automatically"""
        potential_paths = []
        
        # 1. Try ComfyUI's folder_paths (highest priority)
        try:
            models_dir = folder_paths.models_dir
            if models_dir and os.path.exists(models_dir):
                potential_paths.append(models_dir)
                S4APILogger.debug("JanusModelPaths", f"ComfyUI models_dir: {models_dir}")
        except:
            pass
        
        # 2. Relative to current ComfyUI installation (high priority)
        try:
            # From custom_nodes back to ComfyUI root
            comfyui_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
            models_path = os.path.join(comfyui_root, "models")
            if os.path.exists(models_path):
                potential_paths.append(models_path)
                S4APILogger.debug("JanusModelPaths", f"ComfyUI root models: {models_path}")
        except:
            pass
        
        # 3. Search all drives for common ComfyUI installations
        import string
        available_drives = ['%s:' % d for d in string.ascii_uppercase if os.path.exists('%s:' % d)]
        
        # Most common installation patterns
        common_patterns = [
            # Direct ComfyUI installations
            'ComfyUI\\models',
            'ComfyUI-Desktop\\models', 
            'ComfyUI-portable\\ComfyUI\\models',
            'ComfyUI_windows_portable\\ComfyUI\\models',
            
            # AI tool collections
            'AI\\ComfyUI\\models',
            'AI\\Models',
            'AI\\models\\ComfyUI',
            
            # Specific versions
            'ComfyUI-akr-v1.4\\ComfyUI-akr-v1.4\\models',
            'ComfyUI-akr-v1.5\\ComfyUI-akr-v1.5\\models',
            
            # Alternative locations
            'Models\\ComfyUI',
            'machine-learning\\models',
            'deep-learning\\models',
            'stable-diffusion\\models',
            'ComfyUI\\custom_nodes\\models'
        ]
        
        for drive in available_drives:
            for pattern in common_patterns:
                full_path = os.path.join(drive, os.sep, pattern)
                if os.path.exists(full_path):
                    potential_paths.append(full_path)
                    S4APILogger.debug("JanusModelPaths", f"Found drive path: {full_path}")
        
        # 4. Environment variable (user override)
        env_path = os.environ.get('COMFYUI_MODELS_PATH')
        if env_path and os.path.exists(env_path):
            potential_paths.insert(0, env_path)  # Highest priority
            S4APILogger.info("JanusModelPaths", f"Using env COMFYUI_MODELS_PATH: {env_path}")
        
        # Remove duplicates while preserving order (first occurrence has priority)
        seen = set()
        unique_paths = []
        for path in potential_paths:
            normalized_path = os.path.normpath(path.lower())
            if normalized_path not in seen:
                seen.add(normalized_path)
                unique_paths.append(path)
        
        S4APILogger.info("JanusModelPaths", f"Scanning {len(unique_paths)} directories for Janus-Pro models")
        
        return unique_paths

    def get_model_path(self, model_variant: str) -> str:
        """Get the correct model path with intelligent path discovery"""
        
        # Get all potential model directories
        potential_model_dirs = self.find_all_model_paths()
        
        found_models = []
        for models_dir in potential_model_dirs:
            # Check for Janus-Pro directory
            janus_dir = os.path.join(models_dir, "Janus-Pro")
            if os.path.exists(janus_dir):
                # Check for specific model variant
                model_path = os.path.join(janus_dir, model_variant)
                if os.path.exists(model_path):
                    # Verify model files are complete - check for different possible file combinations
                    required_files_combinations = [
                        ['config.json', 'pytorch_model.bin', 'tokenizer.json'],
                        ['config.json', 'model.safetensors', 'tokenizer.json'],
                        ['config.json', 'pytorch_model.bin', 'tokenizer_config.json'],
                        ['config.json', 'model.safetensors', 'tokenizer_config.json']
                    ]
                    
                    model_complete = False
                    for required_files in required_files_combinations:
                        files_exist = all(os.path.exists(os.path.join(model_path, f)) for f in required_files)
                        if files_exist:
                            model_complete = True
                            S4APILogger.info("JanusProModel", f"Found complete model at: {model_path}")
                            S4APILogger.debug("JanusProModel", f"Model files: {required_files}")
                            return model_path
                    
                    if not model_complete:
                        # List actual files found for debugging
                        actual_files = [f for f in os.listdir(model_path) if os.path.isfile(os.path.join(model_path, f))]
                        S4APILogger.warning("JanusProModel", f"Incomplete model found at: {model_path}")
                        S4APILogger.debug("JanusProModel", f"Found files: {actual_files[:10]}...")  # Limit output
                        found_models.append((model_path, False))
                else:
                    S4APILogger.debug("JanusProModel", f"Model variant {model_variant} not found in {janus_dir}")
        
        # Provide simple and direct error message
        error_msg = self.generate_simple_model_error(model_variant, potential_model_dirs, found_models)
        raise ValueError(error_msg)
    
    def generate_simple_model_error(self, model_variant: str, searched_paths: List[str], found_models: List) -> str:
        """Generate simple and actionable error message"""
        
        error_msg = f"❌ {model_variant} model not found!\n\n"
        
        error_msg += "🔧 Quick Solution:\n"
        error_msg += f"1. Download the model:\n"
        error_msg += f"   git clone https://huggingface.co/deepseek-ai/{model_variant}\n\n"
        
        if searched_paths and os.path.exists(searched_paths[0]):
            target_path = os.path.join(searched_paths[0], "Janus-Pro", model_variant)
            error_msg += f"2. Place it in: {target_path}\n\n"
        else:
            error_msg += "2. Place it in your ComfyUI/models/Janus-Pro/ folder\n\n"
        
        error_msg += "📝 Model structure should be:\n"
        error_msg += "   models/Janus-Pro/Janus-Pro-1B/\n"
        error_msg += "     ├── config.json\n"
        error_msg += "     ├── pytorch_model.bin\n"
        error_msg += "     └── tokenizer files...\n\n"
        
        if found_models:
            error_msg += f"⚠️ Found incomplete model at: {found_models[0][0]}\n"
            error_msg += "   Please re-download or check for missing files.\n\n"
        
        if len(searched_paths) > 0:
            error_msg += f"🔍 Searched in {len(searched_paths)} directories.\n"
            error_msg += f"   Primary location: {searched_paths[0]}\n"
        
        return error_msg
    

    def tensor_to_pil(self, image_tensor) -> Image.Image:
        """Convert ComfyUI image tensor to PIL Image"""
        try:
            if len(image_tensor.shape) == 4:
                # Batch of images, take first one
                img_tensor = image_tensor[0]
            else:
                img_tensor = image_tensor
            
            # Convert from torch tensor to PIL Image
            img_array = (img_tensor.cpu().numpy() * 255).astype('uint8')
            pil_image = Image.fromarray(img_array)
            
            # Convert to RGB if needed
            if pil_image.mode != "RGB":
                pil_image = pil_image.convert("RGB")
            
            return pil_image
        
        except Exception as e:
            raise ValueError(f"Failed to convert tensor to PIL image: {str(e)}")

    def resize_image(self, pil_image: Image.Image, max_side: int = 1024) -> Image.Image:
        """Resize image while maintaining aspect ratio"""
        width, height = pil_image.size
        
        if max(width, height) <= max_side:
            return pil_image
        
        if width > height:
            new_width = max_side
            new_height = int(height * max_side / width)
        else:
            new_height = max_side
            new_width = int(width * max_side / height)
        
        return pil_image.resize((new_width, new_height), Image.Resampling.LANCZOS)

    def generate_cache_key(self, model_variant: str, system_prompt: str, image_tensor, 
                          max_tokens: int, temperature: float, seed: int) -> str:
        """Generate cache key for reproducible results"""
        cache_data = {
            "model_variant": model_variant,
            "system_prompt": system_prompt.strip(),
            "max_tokens": max_tokens,
            "temperature": temperature,
            "seed": seed
        }
        
        # Include image hash
        image_hash = hashlib.md5(str(image_tensor.shape).encode() + 
                                str(image_tensor.sum().item()).encode()).hexdigest()[:8]
        cache_data["image_hash"] = image_hash
        
        cache_str = json.dumps(cache_data, sort_keys=True)
        return hashlib.md5(cache_str.encode()).hexdigest()

    def load_from_cache(self, cache_key: str) -> Optional[str]:
        """Load result from cache if exists"""
        cache_file = os.path.join(self.cache_dir, f"{cache_key}_janus.json")
        if os.path.exists(cache_file):
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    cache_data = json.load(f)
                    return cache_data.get("result")
            except Exception as e:
                S4APILogger.warning("JanusProCache", f"Failed to load cache: {e}")
        return None

    def save_to_cache(self, cache_key: str, result: str) -> None:
        """Save result to cache"""
        cache_file = os.path.join(self.cache_dir, f"{cache_key}_janus.json")
        try:
            cache_data = {
                "result": result,
                "timestamp": json.dumps({"time": "cached"})
            }
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            S4APILogger.warning("JanusProCache", f"Failed to save cache: {e}")

    def load_janus_model(self, model_path: str):
        """Load Janus-Pro model and processor with dependency checking"""
        
        # Check dependencies first
        deps = self.check_dependencies()
        missing_deps = [dep for dep, info in deps.items() if not info['installed']]
        
        if missing_deps:
            # Log detailed dependency info for debugging
            for dep, info in deps.items():
                if info['installed']:
                    S4APILogger.info("JanusDependency", f"{dep}: ✅ v{info['version']}")
                else:
                    S4APILogger.warning("JanusDependency", f"{dep}: ❌ {info['error'] or 'Not found'}")
            
            if 'janus' in missing_deps:
                S4APILogger.info("JanusDependency", "Janus library not found, attempting auto-install...")
                if self.install_janus_dependency():
                    # Retry dependency check after installation
                    deps = self.check_dependencies()
                    missing_deps = [dep for dep, info in deps.items() if not info['installed']]
                else:
                    raise RuntimeError(
                        "❌ Janus library installation failed!\n\n"
                        "🔧 Manual installation required:\n"
                        "pip install git+https://github.com/deepseek-ai/Janus.git"
                    )
            
            if missing_deps:
                error_msg = f"❌ Missing required dependencies: {', '.join(missing_deps)}\n\n"
                error_msg += "🔧 Installation commands:\n\n"
                
                for dep in missing_deps:
                    if dep == 'janus':
                        error_msg += "# Install Janus-Pro support\n"
                        error_msg += "pip install git+https://github.com/deepseek-ai/Janus.git\n\n"
                    elif dep == 'transformers':
                        error_msg += "# Install Hugging Face Transformers\n"
                        error_msg += "pip install transformers\n\n"
                    elif dep == 'torch':
                        error_msg += "# Install PyTorch (choose appropriate version)\n"
                        error_msg += "pip install torch\n\n"
                    elif dep == 'PIL':
                        error_msg += "# Install Pillow for image processing\n"
                        error_msg += "pip install Pillow\n\n"
                
                # Add dependency error details
                error_msg += "📋 Detailed error information:\n"
                for dep in missing_deps:
                    if deps[dep]['error']:
                        error_msg += f"  • {dep}: {deps[dep]['error']}\n"
                
                raise RuntimeError(error_msg)
        
        cache_key = ("janus", model_path)
        
        # Check global cache first
        processor = self._GLOBAL_PROCESSOR_CACHE.get(cache_key)
        model = self._GLOBAL_MODEL_CACHE.get(cache_key)
        
        if processor is not None and model is not None:
            return processor, model
        
        # Check if model path exists
        if not os.path.exists(model_path):
            # This should be caught by get_model_path now, but just in case
            raise RuntimeError(f"Model path does not exist: {model_path}")
        
        try:
            # Import after dependency check
            from janus.models import MultiModalityCausalLM, VLChatProcessor
            
            S4APILogger.info("JanusProModel", f"Loading Janus-Pro model from: {model_path}")
            
            if processor is None:
                processor = VLChatProcessor.from_pretrained(model_path, trust_remote_code=True)
                self._GLOBAL_PROCESSOR_CACHE[cache_key] = processor
                S4APILogger.debug("JanusProModel", "Processor loaded successfully")
            
            if model is None:
                device = "cuda" if torch.cuda.is_available() else "cpu"
                
                # Choose optimal dtype based on device and capability
                if torch.cuda.is_available():
                    # Use bfloat16 if supported, otherwise float16
                    try:
                        dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
                    except:
                        dtype = torch.float16
                else:
                    dtype = torch.float32
                
                S4APILogger.info("JanusProModel", f"Loading model with device={device}, dtype={dtype}")
                
                # Load model without dtype parameter (not supported in some versions)
                model = MultiModalityCausalLM.from_pretrained(
                    model_path, 
                    trust_remote_code=True
                )
                
                # Apply dtype and device after loading
                try:
                    model = model.to(device=device, dtype=dtype).eval()
                except Exception as dtype_error:
                    S4APILogger.warning("JanusProModel", f"Failed to set dtype {dtype}, using default: {dtype_error}")
                    model = model.to(device=device).eval()
                self._GLOBAL_MODEL_CACHE[cache_key] = model
                S4APILogger.info("JanusProModel", "Model loaded successfully")
            
            return processor, model
            
        except ImportError as e:
            raise RuntimeError(
                f"\u274c Failed to import Janus models: {str(e)}\n\n"
                "Please ensure janus library is properly installed:\n"
                "pip install git+https://github.com/deepseek-ai/Janus.git"
            )
        except Exception as e:
            # Enhanced error message with more context
            error_msg = (
                f"\u274c Janus-Pro model loading failed: {str(e)}\n\n"
                "\ud83d\udd0d Troubleshooting steps:\n\n"
                "1. \ud83d\udcc1 Verify model files:\n"
                f"   Path: {model_path}\n"
                "   Required: config.json, pytorch_model.bin, tokenizer files\n\n"
                "2. \ud83d\udd04 Try re-downloading the model:\n"
                "   git clone https://huggingface.co/deepseek-ai/Janus-Pro-1B\n\n"
                "3. \ud83d\udcbe Check available memory:\n"
                "   Model requires significant GPU/RAM\n\n"
                "4. \ud83d\udc1b Check dependencies:\n"
                "   pip list | grep -E 'transformers|torch|janus'\n"
            )
            raise RuntimeError(error_msg)

    def analyze_image(self, image, model_variant="Janus-Pro-1B", system_prompt="", 
                     max_tokens=768, temperature=0.6, seed=0):
        """Main function to analyze image and generate prompts"""
        
        # Log API call start
        params = {
            "model": model_variant,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "seed": seed,
            "prompt": system_prompt
        }
        log_api_start("JanusPro", "Janus-Pro Image Analysis", params)
        
        try:
            # Get model path
            log_processing_step("JanusPro", "Locating model")
            model_path = self.get_model_path(model_variant)
            S4APILogger.debug("JanusPro", f"Model path: {model_path}")
            
            # Generate cache key
            cache_key = self.generate_cache_key(model_variant, system_prompt, image, 
                                              max_tokens, temperature, seed)
            
            # Check cache first
            if seed > 0:
                cached_result = self.load_from_cache(cache_key)
                if cached_result:
                    log_cache_hit("JanusPro", cache_key)
                    return (cached_result,)
                else:
                    log_cache_miss("JanusPro", cache_key)
            
            # Convert image
            log_processing_step("JanusPro", "Processing image")
            pil_image = self.tensor_to_pil(image)
            pil_image = self.resize_image(pil_image, max_side=1024)
            S4APILogger.debug("JanusPro", f"Image size: {pil_image.size}")
            
            # Load model
            log_processing_step("JanusPro", "Loading Janus-Pro model")
            processor, model = self.load_janus_model(model_path)
            
            # Prepare input
            conversation = [
                {
                    "role": "<|User|>",
                    "content": f"<image_placeholder>\\n{system_prompt}",
                    "images": [pil_image],
                },
                {"role": "<|Assistant|>", "content": ""},
            ]
            
            # Process inputs
            prepare_inputs = processor(
                conversations=conversation,
                images=[pil_image],
                force_batchify=True,
            )
            
            device = next(model.parameters()).device
            prepare_inputs = prepare_inputs.to(device)
            
            # Generate
            log_processing_step("JanusPro", "Generating analysis")
            inputs_embeds = model.prepare_inputs_embeds(**prepare_inputs)
            
            with torch.no_grad():
                outputs = model.language_model.generate(
                    inputs_embeds=inputs_embeds,
                    attention_mask=prepare_inputs.attention_mask,
                    pad_token_id=processor.tokenizer.eos_token_id,
                    bos_token_id=processor.tokenizer.bos_token_id,
                    eos_token_id=processor.tokenizer.eos_token_id,
                    max_new_tokens=int(max_tokens),
                    do_sample=bool(temperature and temperature > 0.0),
                    temperature=float(temperature) if temperature > 0 else None,
                    top_p=0.95,
                    use_cache=True,
                )
            
            # Decode result
            analysis = processor.tokenizer.decode(
                outputs[0].cpu().tolist(), 
                skip_special_tokens=True
            ).strip()
            
            # Log success
            result_info = f"Generated {len(analysis)} characters"
            preview = analysis[:50] + "..." if len(analysis) > 50 else analysis
            result_info += f", Preview: {preview}"
            log_api_success("JanusPro", "Janus-Pro Image Analysis", result_info)
            
            # Save to cache
            if seed > 0:
                self.save_to_cache(cache_key, analysis)
                S4APILogger.cache("JanusPro", "Result saved to cache")
            
            return (analysis,)
            
        except Exception as e:
            error_msg = f"Janus-Pro analysis failed: {str(e)}"
            S4APILogger.error("JanusPro", error_msg)
            raise ValueError(error_msg)
