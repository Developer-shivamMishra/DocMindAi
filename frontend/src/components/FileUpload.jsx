import { LoaderCircle,UploadCloud } from "lucide-react";
import { useDropzone } from "react-dropzone"

const FileUpload=({onUpload,uploading})=>{

    const{getRootProps,getInputProps,isDragActive,fileRejections} = useDropzone({
        accept:{
            "application/pdf" : [".pdf"]
        },
        multiple:false,
        maxSize:10*1024*1024,
        disabled:uploading,

        onDrop:(acceptedFiles=>{
            if(acceptedFiles.length>0){
                onUpload(acceptedFiles[0])
            }
        })
    })
    return(
        <>
            <div
                {...getRootProps()}
                className={`rounded-xl border-2 border-dashed
                p-6 text-center transition-colors
                ${
                    uploading
                        ? "cursor-not-allowed opacity-60"
                        : "cursor-pointer"
                }
                ${
                    isDragActive
                        ? "border-indigo-500 bg-tint"
                        : "border-outline hover:border-indigo-400"
                }`}
            >
                <input {...getInputProps()} />

                {uploading ? (
                    <LoaderCircle
                        size={28}
                        className="mx-auto mb-3 animate-spin text-accent"
                    />
                ) : (
                    <UploadCloud
                        size={28}
                        className="mx-auto mb-3 text-accent"
                    />
                )}

                <p className="text-sm font-medium">
                    {uploading
                        ? "Indexing document..."
                        : isDragActive
                        ? "Drop your PDF here"
                        : "Upload PDF"}
                </p>

                <p className="mt-1 text-xs text-muted">
                    Drag and drop or click · Max 10 MB
                </p>
            </div>

            {fileRejections.length > 0 && (
                <p
                    role="alert"
                    className="mt-2 text-xs text-danger"
                >
                    Please select one PDF up to 10 MB.
                </p>
            )}
        </>
    );
}

export default FileUpload;
