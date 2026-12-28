#Deep neural network from scratch, NumPy only
#The functions are copied from 03_dnn_from_scratch.ipynb so that the next notebooks can import them.
#training() is changed: the optimizer can be chosen, and time and number of updates are saved.
#Task 8 added L1, L2, inverted dropout and early stopping. They are off unless a value is given.
import time
import numpy as np
import pandas as pd
from optimizers import initialize_optimizer,update_parameters

def initialize_parameters(nn_model,seed_value,method='he'):
    np.random.seed(seed_value)
    parameters={}
    #input layer has no weights, so we start from layer 1
    for l in range(1,len(nn_model)):
        n_in=nn_model[l-1]['units']
        n_out=nn_model[l]['units']
        if method=='random':
            scale=0.01
        if method=='xavier':
            scale=np.sqrt(2/(n_in+n_out))
        if method=='he':
            scale=np.sqrt(2/n_in)
        parameters['W'+str(l)]=np.random.randn(n_out,n_in)*scale
        parameters['B'+str(l)]=np.zeros((n_out,1))
    return parameters

def sigmoid(Z):
    return 1/(1+np.exp(-Z))

def tanh(Z):
    return np.tanh(Z)

def relu(Z):
    return np.maximum(0,Z)

def leaky_relu(Z):
    return np.where(Z>0,Z,0.01*Z)

def softmax(Z):
    e=np.exp(Z-np.max(Z,axis=0,keepdims=True))
    return e/np.sum(e,axis=0,keepdims=True)

def forward_propagation(X,parameters,nn_model,dropout_rate=1):
    #dropout_rate is the probability of KEEPING a neuron, as in the lecture. 1 = no dropout
    forward_cache={}
    forward_cache['A0']=X
    for l in range(1,len(nn_model)):
        W=parameters['W'+str(l)]
        B=parameters['B'+str(l)]
        Z=np.dot(W,forward_cache['A'+str(l-1)])+B
        activation=nn_model[l]['activation']
        if activation=='sigmoid':
            A=sigmoid(Z)
        if activation=='tanh':
            A=tanh(Z)
        if activation=='relu':
            A=relu(Z)
        if activation=='leaky_relu':
            A=leaky_relu(Z)
        if activation=='softmax':
            A=softmax(Z)
        if dropout_rate<1 and l<len(nn_model)-1:      #hidden layers only
            D=np.random.rand(A.shape[0],A.shape[1])<dropout_rate
            A=A*D/dropout_rate
            forward_cache['D'+str(l)]=D
        forward_cache['Z'+str(l)]=Z
        forward_cache['A'+str(l)]=A
    AL=forward_cache['A'+str(len(nn_model)-1)]
    return AL,forward_cache

def compute_cost(Y,AL):
    n=Y.shape[1]
    cost=-(1/n)*np.sum(Y*np.log(AL+1e-8))
    return cost

def penalty(parameters,n,l1=0,l2=0):
    #added to the cost: L1 = l1/n * sum of |W|,  L2 = l2/(2n) * sum of W^2. The biases are not included
    total=0
    for name in parameters:
        if name[0]=='W':
            W=parameters[name]
            total=total+(l1/n)*np.sum(np.abs(W))+(l2/(2*n))*np.sum(W**2)
    return total

def sigmoid_dZ(dA,Z):
    S=sigmoid(Z)
    return dA*S*(1-S)

def tanh_dZ(dA,Z):
    return dA*(1-np.tanh(Z)**2)

def relu_dZ(dA,Z):
    dZ=np.array(dA,copy=True)
    dZ[Z<=0]=0
    return dZ

def leaky_relu_dZ(dA,Z):
    return np.where(Z>0,dA,0.01*dA)

def backward_propagation(forward_cache,parameters,nn_model,Y,AL,l1=0,l2=0,dropout_rate=1):
    n=Y.shape[1]
    grads={}
    for l in reversed(range(1,len(nn_model))):
        Z_curr=forward_cache['Z'+str(l)]
        A_prev=forward_cache['A'+str(l-1)]
        W_curr=parameters['W'+str(l)]
        activation=nn_model[l]['activation']
        if 'D'+str(l) in forward_cache:      #the dropped neurons get no gradient
            dA_prev=dA_prev*forward_cache['D'+str(l)]/dropout_rate
        if activation=='softmax':
            dZ=AL-Y
        if activation=='sigmoid':
            dZ=sigmoid_dZ(dA_prev,Z_curr)
        if activation=='tanh':
            dZ=tanh_dZ(dA_prev,Z_curr)
        if activation=='relu':
            dZ=relu_dZ(dA_prev,Z_curr)
        if activation=='leaky_relu':
            dZ=leaky_relu_dZ(dA_prev,Z_curr)
        grads['dW'+str(l)]=np.dot(dZ,A_prev.T)/n
        if l1>0:
            grads['dW'+str(l)]=grads['dW'+str(l)]+(l1/n)*np.sign(W_curr)
        if l2>0:
            grads['dW'+str(l)]=grads['dW'+str(l)]+(l2/n)*W_curr
        grads['dB'+str(l)]=np.sum(dZ,axis=1,keepdims=True)/n
        dA_prev=np.dot(W_curr.T,dZ)
    return grads

def make_batches(X,Y,batch_size):
    order=np.random.permutation(X.shape[1])      #shuffling
    batches=[]
    for i in range(0,X.shape[1],batch_size):
        indx=order[i:i+batch_size]
        if len(indx)==batch_size:      #skip the leftover batch
            batches.append((X[:,indx],Y[:,indx]))
    return batches

def accuracy(Y,AL):
    return np.mean(np.argmax(AL,axis=0)==np.argmax(Y,axis=0))

def training(X,Y,X_val,Y_val,nn_model,epochs,lr,batch_size,optimizer='gd',beta=0.9,method='he',seed_value=3,show=False,
             l1=0,l2=0,dropout_rate=1,patience=None):
    #patience: early stopping. Stop when the validation loss has not improved for this many epochs,
    #and return the weights of the best epoch. None = train for all the epochs and return the last weights
    parameters=initialize_parameters(nn_model,seed_value,method)
    state=initialize_optimizer(parameters)
    history=[]
    batch_costs=[]
    updates=0
    train_time=0
    best_loss=np.inf
    for epoch in range(1,epochs+1):
        start=time.perf_counter()
        for X_batch,Y_batch in make_batches(X,Y,batch_size):
            AL,forward_cache=forward_propagation(X_batch,parameters,nn_model,dropout_rate)
            batch_costs.append(compute_cost(Y_batch,AL)+(penalty(parameters,batch_size,l1,l2) if l1>0 or l2>0 else 0))
            grads=backward_propagation(forward_cache,parameters,nn_model,Y_batch,AL,l1,l2,dropout_rate)
            parameters=update_parameters(optimizer,parameters,grads,lr,state,beta)
            updates=updates+1
        train_time=train_time+time.perf_counter()-start      #time of the monitoring below is not counted
        #performance monitoring: all the neurons are used, and the penalty is not included
        AL_train,_=forward_propagation(X,parameters,nn_model)
        AL_val,_=forward_propagation(X_val,parameters,nn_model)
        history.append([epoch,updates,train_time,compute_cost(Y,AL_train),accuracy(Y,AL_train),compute_cost(Y_val,AL_val),accuracy(Y_val,AL_val)])
        if show and (epoch==1 or epoch%5==0):
            print('Epoch',epoch,' train loss %.3f  train accuracy %.3f  val loss %.3f  val accuracy %.3f'%tuple(history[-1][3:]))
        if patience is not None:
            if history[-1][5]<best_loss:
                best_loss=history[-1][5]
                best_epoch=epoch
                best_parameters=dict(parameters)
            elif epoch-best_epoch>=patience:
                break
    if patience is not None:
        parameters=best_parameters
    history=pd.DataFrame(history,columns=['epoch','updates','time','train loss','train accuracy','val loss','val accuracy'])
    return parameters,history,batch_costs
