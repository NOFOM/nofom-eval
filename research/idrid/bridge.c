// Minimal CPU inference interface for one frozen ONNX image classifier.
#include "onnxruntime_c_api.h"
#include <stdio.h>
#include <math.h>
static const OrtApi* o;
static OrtEnv *env;
static OrtSession *session;
static OrtMemoryInfo *memory;
static OrtAllocator *alloc;
static char *input,*output;
#define TRY(e) do{OrtStatus *s=(e); if(s){fprintf(stderr,"ORT error: %s\n",o->GetErrorMessage(s));o->ReleaseStatus(s);return 1;}}while(0)
const char* version(void){return OrtGetApiBase()->GetVersionString();}
int setup(const char* file, int threads){
 o=OrtGetApiBase()->GetApi(ORT_API_VERSION);
 if(!o||threads<1||threads>2)return 1;
 OrtSessionOptions *options;
 TRY(o->CreateEnv(ORT_LOGGING_LEVEL_ERROR,"bench",&env));
 TRY(o->CreateSessionOptions(&options));
 TRY(o->SetIntraOpNumThreads(options,threads));
 TRY(o->SetInterOpNumThreads(options,1));
 TRY(o->SetSessionGraphOptimizationLevel(options,ORT_ENABLE_ALL));
 TRY(o->CreateSession(env,file,options,&session));
 o->ReleaseSessionOptions(options);
 TRY(o->GetAllocatorWithDefaultOptions(&alloc));
 TRY(o->SessionGetInputName(session,0,alloc,&input));
 TRY(o->SessionGetOutputName(session,0,alloc,&output));
 TRY(o->CreateCpuMemoryInfo(OrtArenaAllocator,OrtMemTypeDefault,&memory));
 return 0;
}
int predict(float *x, float *result) {
 int64_t shape[]={1,3,224,224};
 OrtValue *in=NULL,*out=NULL;
 TRY(o->CreateTensorWithDataAsOrtValue(memory,x,3*224*224*sizeof(float),shape,4,ONNX_TENSOR_ELEMENT_DATA_TYPE_FLOAT,&in));
 const char* inames[]={input},*onames[]={output};
 TRY(o->Run(session,NULL,inames,(const OrtValue*const*)&in,1,onames,1,&out));
 OrtTensorTypeAndShapeInfo *info;
 ONNXTensorElementDataType typ;
 size_t n;
 TRY(o->GetTensorTypeAndShape(out,&info));
 TRY(o->GetTensorShapeElementCount(info,&n));
 TRY(o->GetTensorElementType(info,&typ));
 if(n!=5 || typ!=ONNX_TENSOR_ELEMENT_DATA_TYPE_FLOAT)return 2;
 float *z;
 TRY(o->GetTensorMutableData(out,(void**)&z));
 for(int i=0;i<5;i++)result[i]=z[i];
 o->ReleaseTensorTypeAndShapeInfo(info);o->ReleaseValue(in);o->ReleaseValue(out);
 return 0;
}
