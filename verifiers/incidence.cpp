// Coordinate implementation. Recursively enumerate all coefficients -2,...,2.
#include <algorithm>
#include <array>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <sstream>
#include <stdexcept>
#include <vector>
using namespace std;
using V=array<int,15>;
using P=pair<int,int>;
using Dict=map<int,V>;
using Table=map<V,set<P>>;
V w[59]{};
void check(bool ok) { if (!ok) throw runtime_error("incidence test failed"); }
V add(V x,const V& y,int a=1){
    for(int j=0;j<15;++j) x[j]+=a*y[j];
    return x;
}
V norm(V x){
    for(int i:x) if(i!=0) return i>0?x:add({},x,-1);
    return x;
}
Table make_table(const Dict& d){
    set<V> unique;
    Table out;
    for(auto& [i,x]:d){
        check(x!=V{} && unique.insert(norm(x)).second);
        for(auto& [j,y]:d) if(j>=i){
            for(int s:{-1,1}) out[norm(add(x,y,s))].insert({i,j});
        }
    }
    return out;
}
struct Stats{
    int tables=0,depth=0,leaves=0,primitive=0,tautology=0,anchor=0,adjacent=0,exception=0;
} cnt;
void search(const Dict& d,const Table& tbl,vector<int> ids,int first=0,int second=0){
    ++cnt.tables;
    vector<int> used,coef;
    auto walk=[&](auto&& self,int j,V total,int maxcoef,bool primitive)->void {
        cnt.depth=max(cnt.depth,j);
        if(j<int(ids.size())){
            int key=ids[j];
            for(int k=-2;k<=2;++k){
                if(k){used.push_back(key);coef.push_back(k);}
                self(self,j+1,add(total,d.at(key),k),max(maxcoef,abs(k)),primitive||abs(k)==1);
                if(k){used.pop_back();coef.pop_back();}
            }
            return;
        }
        ++cnt.leaves;
        if(!primitive) return;
        ++cnt.primitive;
        check(total!=V{});
        if(used.size()<=3 && maxcoef==1){
            check(any_of(total.begin(),total.end(),[](int x){return x%2!=0;}));
        }
        auto it=tbl.find(norm(total));
        if(it==tbl.end()) return;
        for(auto [a,b]:it->second){
            if(maxcoef==2){check(a!=b); continue;}
            if(used==vector<int>{a,b}) ++cnt.tautology;
            else if(used==vector<int>{24}){
                check(P(a,b)==P(19,34)||P(a,b)==P(26,37));
                ++cnt.anchor;
            } else if(used==vector<int>{26}){
                check(P(a,b)==P(24,37)); ++cnt.anchor;
            } else if(used==vector<int>{59}){
                check(first>0 && (P(a,b)==P(first,23)||P(a,b)==P(second,60)));
                ++cnt.adjacent;
            } else {
                check(first==0 && used==vector<int>{1,3,4,5} && a==23 && b==23);
                check(coef[0]==-coef[1] && coef[1]==coef[2] && coef[0]==coef[3]);
                ++cnt.exception;
            }
        }
    };
    walk(walk,0,V{},0,false);
}
int main(int argc,char** argv){
  try{
    check(argc==2);
    ifstream in(argv[1]);
    string line;
    getline(in,line);
    check(line=="brent-v1 3 5 5 58 Z");
    Dict f;
    int size4=0;
    for(int i=1;i<=58;++i){
        check(bool(getline(in,line)));
        istringstream ss(line.substr(line.rfind('|')+1));
        int l=0;
        for(int& x:w[i]){
            check(bool(ss>>x) && x>=-1 && x<=1);
            l+=abs(x);
        }
        check(l>0);
        if(l>1) f[i]=w[i];
        size4+=abs(w[i][3]);
    }
    check(!getline(in,line) && f.size()==46 && size4==15);
    check(!w[24][3]&&!w[26][3]&&w[19][3]&&w[34][3]);
    for(int i=1;i<=15;++i) f[-i][i-1]=1;
    auto table=make_table(f);
    for(int h:{24,26}) search(f,table,{1,2,3,4,5,6,h});
    array<int,4> route={1,3,4,5};
    do{
        Dict d=f;
        V x=w[23];
        int pos=59;
        for(int k:route){
            x=add(x,w[k],(k==1||k==5)?1:-1);
            if(pos<=61) d[pos++]=x;
        }
        check(add(x,w[23])==V{});
        auto ext=make_table(d);
        for(int h:{24,26}) search(d,ext,{2,6,h,59},route[0],route[1]);
    }while(next_permutation(route.begin(),route.end()));
    cout<<"OK "<<cnt.tables<<' '<<cnt.depth<<' '<<cnt.leaves<<' '<<cnt.primitive<<' '
        <<cnt.tautology<<' '<<cnt.anchor<<' '<<cnt.adjacent<<' '<<cnt.exception<<'\n';
    return 0;
  } catch(const exception& e){cerr<<e.what()<<'\n';return 1;}
}
