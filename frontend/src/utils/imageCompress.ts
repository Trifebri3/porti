export interface CompressedFileResult {
  file: File;
  originalSize: number;
  compressedSize: number;
  previewUrl: string;
}

const MAX_DIMENSION = 1600;
const QUALITY = 0.8;

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export async function compressImageIfNeeded(file: File): Promise<CompressedFileResult> {
  const isImage =
    file.type.startsWith('image/') ||
    /\.(png|jpe?g|webp|bmp|heic)$/i.test(file.name);

  if (!isImage || file.type === 'image/gif' || file.type === 'image/svg+xml') {
    return {
      file,
      originalSize: file.size,
      compressedSize: file.size,
      previewUrl: isImage ? URL.createObjectURL(file) : '',
    };
  }

  return new Promise((resolve) => {
    const img = new Image();
    const objectUrl = URL.createObjectURL(file);

    img.onload = () => {
      URL.revokeObjectURL(objectUrl);
      let { width, height } = img;
      if (width > MAX_DIMENSION || height > MAX_DIMENSION) {
        if (width >= height) {
          height = Math.round((height * MAX_DIMENSION) / width);
          width = MAX_DIMENSION;
        } else {
          width = Math.round((width * MAX_DIMENSION) / height);
          height = MAX_DIMENSION;
        }
      }

      const canvas = document.createElement('canvas');
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext('2d');
      if (!ctx) {
        resolve({
          file,
          originalSize: file.size,
          compressedSize: file.size,
          previewUrl: URL.createObjectURL(file),
        });
        return;
      }

      ctx.drawImage(img, 0, 0, width, height);
      canvas.toBlob(
        (blob) => {
          if (!blob || blob.size >= file.size) {
            resolve({
              file,
              originalSize: file.size,
              compressedSize: file.size,
              previewUrl: URL.createObjectURL(file),
            });
            return;
          }
          const baseName = file.name.replace(/\.[^.]+$/, '');
          const compressedFile = new File([blob], `${baseName}.webp`, {
            type: 'image/webp',
            lastModified: Date.now(),
          });
          resolve({
            file: compressedFile,
            originalSize: file.size,
            compressedSize: compressedFile.size,
            previewUrl: URL.createObjectURL(compressedFile),
          });
        },
        'image/webp',
        QUALITY
      );
    };

    img.onerror = () => {
      URL.revokeObjectURL(objectUrl);
      resolve({
        file,
        originalSize: file.size,
        compressedSize: file.size,
        previewUrl: '',
      });
    };

    img.src = objectUrl;
  });
}
