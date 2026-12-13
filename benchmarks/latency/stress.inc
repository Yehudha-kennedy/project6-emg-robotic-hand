// Injection in a temporary replay translation unit after parsing, before calibration.
const char *mode = std::getenv("R4_CASE");
std::string trial = mode ? mode : "control";
std::mt19937 rng(4107);
std::normal_distribution<float> noise(0,1);
std::vector<float> raw0=m0,raw1=m1;
for(int i=1;i<N;i++){
    if(trial=="swap") std::swap(m0[i],m1[i]);
    if(trial=="missing1" && rng()%100==0){m0[i]=m0[i-1];m1[i]=m1[i-1];}
    float j=0.25f*(int(rng()%3)-1);
    for(int c=0;c<2;c++){
        float &v=c?m1[i]:m0[i];
        const auto &a=c?raw1:raw0;
        if(trial=="noise5") v+=5*noise(rng);
        if(trial=="noise20") v+=20*noise(rng);
        if(trial=="drift") v+=100*std::sin(i*0.00125663706);
        if(trial=="gain70") v=1650+(v-1650)*.70;
        if(trial=="mismatch") v=1650+(v-1650)*(c?1.2:.8);
        if(trial=="clip") v=std::max(1250.f,std::min(2050.f,v));
        if(trial=="jitter" && i<N-1) v+=std::abs(j)*(a[i+(j<0?-1:1)]-v);
    }
}
if(trial=="swap") std::swap(m0[0],m1[0]);
