// Independent test: no quotient echelon coordinates. Name a coset by its minimum matrix,
// keep only six-bit differences in the slice space; at most one extra relation per triple.
#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <unordered_map>
#include <vector>
using namespace std;
using Word=uint64_t;
void demand(bool ok){if(!ok)throw runtime_error("plane checker input");}
struct Inside {
    unsigned stack[64]{0};int n=1;
    void extend(unsigned arg){
        if(find(stack,stack+n,arg)!=stack+n)return;
        demand(n<64);for(int i=0;i<n;i++)stack[i+n]=stack[i]^arg;n*=2;
    }
    void insert(const vector<unsigned> &v){for(unsigned x:v)extend(x);}
    int dim()const{return countr_zero(unsigned(n));}
};
struct Row {Word id,anchor;vector<unsigned> differences;};
int main(int argc,char **argv){
    if(argc!=2)return 3;
    ifstream in(argv[1]);int count;demand(bool(in>>count));
    for(int r=0;r<count;r++){
        int n;demand(bool(in>>n));array<Word,64>L{};
        for(int j=0;j<n;j++){
            unsigned x,y,z;demand(bool(in>>x>>y>>z));
            Word f=0;for(unsigned i=z;i;i&=i-1)f|=Word(y)<<(6*countr_zero(i));
            for(unsigned s=1;s<64;s++)if(popcount(x&s)%2)L[s]^=f;
        }
        unordered_map<Word,unsigned> index;
        for(unsigned s=0;s<64;s++)index.emplace(L[s],s);
        demand(index.size()==64);
        unordered_map<Word,int> lookup;vector<Row> bins;Inside small;
        for(unsigned packed=1;packed<4096;packed++){
            unsigned u=packed/64,v=packed%64;
            if(!u||!v)continue;
            Word f=0;for(unsigned i=0;i<6;i++)if(u&(1u<<i))f|=Word(v)<<(6*i);
            Word w=f;for(Word x:L)w=min(w,f^x);
            if(!w){small.extend(index.at(f));continue;}
            auto [it,created]=lookup.emplace(w,int(bins.size()));
            if(created)bins.push_back({w,f,{}});
            else{Row &b=bins[it->second];b.differences.push_back(index.at(f^b.anchor));}
        }
        // min(f+L) is F2-linear: it is the unique representative with every leading
        // coordinate of a row-echelon basis cleared. Check additivity on this matrix basis.
        array<Word,36> nf{};
        for(int i=0;i<36;i++){nf[i]=Word(1)<<i;for(Word t:L)nf[i]=min(nf[i],(Word(1)<<i)^t);}
        for(auto &b:bins){Word m=0;for(Word s=b.anchor;s;s&=s-1)m^=nf[countr_zero(s)];demand(m==b.id);}
        int best=small.dim();uint64_t visits=0;
        for(size_t i=0;i<bins.size();i++){
            const auto &a=bins[i];Inside A=small;A.insert(a.differences);best=max(best,A.dim());
            for(size_t j=i+1;j<bins.size();j++){
                ++visits;const auto &b=bins[j];auto it=lookup.find(a.id^b.id);
                int limit=A.dim()+int(b.differences.size());
                if(it!=lookup.end())limit+=1+int(bins[it->second].differences.size());
                if(limit<=best)continue;
                Inside full=A;full.insert(b.differences);
                if(it!=lookup.end()){
                    const auto &c=bins[it->second];full.insert(c.differences);
                    full.extend(index.at(a.anchor^b.anchor^c.anchor));
                }
                best=max(best,full.dim());
            }
        }
        cout<<small.dim()<<' '<<bins.size()<<' '<<visits<<' '<<best<<' '<<(best==6)<<'\n';
    }
}
