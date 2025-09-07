import requests
import os
import hashlib
from urllib.parse import urlparse, urlunparse
import mimetypes
import tempfile
from pathlib import Path

class UbuntuImageFetcher:
    def __init__(self):
        self.downloaded_hashes = set()
        self.session = requests.Session()
        # Set a custom user agent to identify ourselves
        self.session.headers.update({
            'User-Agent': 'UbuntuImageFetcher/1.0 (Ubuntu; Linux x86_64)'
        })
        
    def is_safe_url(self, url):
        """Check if URL uses a safe scheme and points to a reasonable domain"""
        parsed = urlparse(url)
        
        # Allow only HTTP and HTTPS schemes
        if parsed.scheme not in ('http', 'https'):
            return False
            
        # Optional: Add domain allowlist/blocklist here
        # For example, you might want to block internal IP addresses
        
        return True
        
    def get_content_type(self, response):
        """Extract and validate content type from response"""
        content_type = response.headers.get('Content-Type', '').lower()
        
        # Check if content type indicates an image
        if not content_type.startswith('image/'):
            return None
            
        return content_type
        
    def generate_filename(self, url, content_type):
        """Generate a safe filename from URL and content type"""
        parsed_url = urlparse(url)
        basename = os.path.basename(parsed_url.path)
        
        # If no filename in URL, generate one based on content type
        if not basename or '.' not in basename:
            extension = mimetypes.guess_extension(content_type) or '.bin'
            basename = f"image{extension}"
            
        # Clean filename to remove potentially harmful characters
        basename = "".join(c for c in basename if c.isalnum() or c in ('-', '_', '.')).rstrip()
        
        return basename
        
    def calculate_hash(self, content):
        """Calculate SHA-256 hash of content for duplicate detection"""
        return hashlib.sha256(content).hexdigest()
        
    def download_image(self, url):
        """Download an image from URL with safety checks"""
        if not self.is_safe_url(url):
            print(f"✗ Skipping unsafe URL: {url}")
            return False
            
        try:
            # First, make a HEAD request to check headers
            head_response = self.session.head(url, timeout=10, allow_redirects=True)
            head_response.raise_for_status()
            
            # Check content type before downloading
            content_type = self.get_content_type(head_response)
            if not content_type:
                print(f"✗ URL does not point to an image: {url}")
                return False
                
            # Check content length to avoid huge files
            content_length = head_response.headers.get('Content-Length')
            if content_length and int(content_length) > 10 * 1024 * 1024:  # 10MB limit
                print(f"✗ File too large: {content_length} bytes")
                return False
                
            # Now download the actual content
            response = self.session.get(url, timeout=10, stream=True)
            response.raise_for_status()
            
            # Read content in chunks to avoid memory issues with large files
            content = b''
            for chunk in response.iter_content(chunk_size=8192):
                content += chunk
                # Safety check: don't download more than 15MB even if server lies
                if len(content) > 15 * 1024 * 1024:
                    raise ValueError("File too large during download")
                    
            # Check for duplicates
            content_hash = self.calculate_hash(content)
            if content_hash in self.downloaded_hashes:
                print(f"✗ Duplicate image skipped: {url}")
                return False
                
            # Generate filename and save
            filename = self.generate_filename(url, content_type)
            filepath = os.path.join("Fetched_Images", filename)
            
            # Ensure we don't overwrite existing files
            counter = 1
            base, ext = os.path.splitext(filepath)
            while os.path.exists(filepath):
                filepath = f"{base}_{counter}{ext}"
                counter += 1
                
            with open(filepath, 'wb') as f:
                f.write(content)
                
            # Record the hash of downloaded content
            self.downloaded_hashes.add(content_hash)
            
            print(f"✓ Successfully fetched: {filename}")
            print(f"✓ Image saved to {filepath}")
            return True
            
        except requests.exceptions.RequestException as e:
            print(f"✗ Connection error for {url}: {e}")
        except Exception as e:
            print(f"✗ An error occurred with {url}: {e}")
            
        return False
        
    def process_urls(self, urls):
        """Process multiple URLs"""
        success_count = 0
        for url in urls:
            url = url.strip()
            if url:  # Skip empty URLs
                if self.download_image(url):
                    success_count += 1
                    
        return success_count

def main():
    print("Welcome to the Ubuntu Image Fetcher")
    print("A tool for mindfully collecting images from the web\n")
    
    # Create directory if it doesn't exist
    os.makedirs("Fetched_Images", exist_ok=True)
    
    fetcher = UbuntuImageFetcher()
    
    # Get URLs from user
    urls_input = input("Please enter image URLs (separated by commas or spaces): ")
    
    # Split input by both commas and spaces
    import re
    urls = re.split(r'[,\s]+', urls_input)
    urls = [url for url in urls if url]  # Remove empty strings
    
    if not urls:
        print("No URLs provided.")
        return
        
    print(f"\nProcessing {len(urls)} URLs...\n")
    
    success_count = fetcher.process_urls(urls)
    
    print(f"\n✓ Successfully downloaded {success_count} of {len(urls)} images")
    print("Connection strengthened. Community enriched.")

if __name__ == "__main__":
    main()