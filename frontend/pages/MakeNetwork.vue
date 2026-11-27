<template>
    <div>
      <div class=" flex py-8 px-4">
        <!-- Stepper -->
        <div class="w-1/5 border-r py-10 space-y-5 px-2">
          <FormStepper :steps="steps" :getStepState="getStepState" :goToStep="goToStep" />
        </div>
  
        <!-- Form Section -->
        <div class="w-4/6 border-r px-2 flex flex-col space-y-6  justify-start">
          
          <form v-if="!submitted" @submit.prevent="onSubmit" class=" items-start space-y-6">
            <h1 class="text-2xl font-bold">Create Your Own Network</h1>
            <div v-if="currentStep === 0" class=" flex flex-row space-x-6">
              <div>
                <h1 class=" text-xl "> Step {{ steps[currentStep].step }}:</h1>
              </div>
              <div class=" space-y-4">
                <p class="text-xl">
                  Cancer Types acquired from the 
                  <a href="https://portal.gdc.cancer.gov/" target="_blank" class="text-primary hover:underline">
                    Genomic Data Commons (GDC)
                  </a>
                </p>
                <FormField v-slot="{ componentField, value }" name="cancerType">
                  <FormItem class="flex items-center space-x-4">
                    <!-- Flex container with spacing -->
                    <FormLabel class="text-xl font-normal whitespace-nowrap">Cancer Type</FormLabel>
                    <!-- Label with nowrap to prevent line breaks -->
                    <Select 
                      v-model="formValues[currentStep].cancerType" 
                      v-bind="componentField" 
                      @change="validateField('cancerType')" 
                      class="flex-1"
                    >
                      <FormControl>
                        <SelectTrigger class="w-[280px] h-[50px]">
                          <SelectValue placeholder="Select a type of cancer" class="text-lg" />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        <SelectGroup>
                          <SelectItem
                            v-for="(type, index) in cancerTypes"
                            :key="index"
                            :value="type"
                          >
                            {{ type }}
                          </SelectItem>
                        </SelectGroup>
                      </SelectContent>
                    </Select>
                  </FormItem>
                </FormField>

                    <span v-if="errors['cancerType']" class="text-red-500">{{ errors['cancerType'] }}</span>
              </div>

            </div>
  
            <div v-else-if="currentStep === 1" class="flex flex-col space-y-6">
                <!-- Step2a div -->
                <div class="  flex flex-col border-b space-y-4">
                  <div >
                    <h1 class="text-xl font-normal">Perform differentially expressed gene analysis on GDC data</h1>
                  </div>
                  <div class="">
                    <p>*This step will incorporate cancer-specific differentially expressed nodes</p>
                  </div>
                  <div class=" space-y-4 px-20 ">
                    <!-- <h1 class="text-xl font-normal"> {{ steps[currentStep].title }}</h1> -->
                    <FormField v-slot="{ componentField }" name="minlog2foldchange">
                      <FormItem class="flex items-center space-x-4">
                        <!-- Flex container with spacing -->
                        <FormLabel class="text-xl font-normal whitespace-nowrap w-[220px]">Minimum Log<sub>2</sub> Fold Change</FormLabel>
                        <!-- Add whitespace-nowrap to prevent label wrapping -->
                        <NumberField 
                          class="gap-2 w-60 h-10" 
                          v-bind="componentField" 
                          v-model="formValues[currentStep].minlog2foldchange" 
                          :step="0.1"
                        >
                          <NumberFieldContent class="h-full">
                            <NumberFieldDecrement class="h-full w-10" />
                            <FormControl class="h-full">
                              <NumberFieldInput class="h-full text-xl" />
                            </FormControl>
                            <NumberFieldIncrement class="h-full w-10" />
                          </NumberFieldContent>
                        </NumberField>
                      </FormItem>
                      <span v-if="errors.minlog2foldchange" class="text-red-500">{{ errors.minlog2foldchange }}</span>
                    </FormField>
  
                    <FormField v-slot="{ componentField }" name="maxlog2foldchange">
                      <FormItem class="flex items-center space-x-4">
                        <FormLabel class="text-xl font-normal whitespace-nowrap w-[220px]">Maximum Log<sub>2</sub> Fold Change</FormLabel>
                        <NumberField 
                          class="gap-2 w-60 h-10" 
                          v-bind="componentField" 
                          v-model="formValues[currentStep].maxlog2foldchange" 
                          :step="0.1"
                        >
                          <NumberFieldContent class="h-full">
                            <NumberFieldDecrement class="h-full w-10" />
                            <FormControl class="h-full">
                              <NumberFieldInput class="h-full text-xl" />
                            </FormControl>
                            <NumberFieldIncrement class="h-full w-10" />
                          </NumberFieldContent>
                        </NumberField>
                      </FormItem>
                      <span v-if="errors.maxlog2foldchange" class="text-red-500">{{ errors.maxlog2foldchange }}</span>
                    </FormField>

                    <FormField v-slot="{ componentField }" name="p-value">
                      <FormItem class="flex items-center space-x-4">
                        <FormLabel class="text-xl text-end font-normal whitespace-nowrap w-[220px]">p-value</FormLabel>
                        <NumberField 
                          class="gap-2 w-60 h-10" 
                          v-bind="componentField" 
                          v-model="formValues[currentStep].p_value" 
                          :step="0.01"
                        >
                          <NumberFieldContent class="h-full">
                            <NumberFieldDecrement class="h-full w-10" />
                            <FormControl class="h-full">
                              <NumberFieldInput class="h-full text-xl" />
                            </FormControl>
                            <NumberFieldIncrement class="h-full w-10" />
                          </NumberFieldContent>
                        </NumberField>
                      </FormItem>
                      <span v-if="errors.p_value" class="text-red-500">{{ errors.p_value }}</span>
                    </FormField>

                  </div>
                  <Field v-slot="{ field }" name="download_detailed_a" type="checkbox" >
                    <label class=" flex flex-row gap-1 py-2">
                      <input type="checkbox" name="download_detailed_a" v-bind="field" v-model="formValues[currentStep].download_detailed_a"  />
                      Download detailed file for this step
                    </label>
                  </Field>
                </div>
                  
                
                <!-- Step2b div -->
                <div class="flex flex-col border-b-2 border-black space-y-4">
                    <h1 class="text-xl"> Get the most frequently mutated nodes from GDC</h1>
                    <div>
                      <p>*This step will incorporate cancer-specific frequently mutated nodes from GDC</p>
                    </div>
                    <div class=" flex flex-col space-y-4 px-[70px]">
                      <!-- <h1 class="text-xl  "> Get the most frequently mutated nodes from GDC</h1> -->
                      <Field v-slot="{ field }" name="mutational_frequency" type="checkbox" >
                        <label class=" text-xl  ">
                          <input type="checkbox" name="mutational_frequency" v-bind="field" v-model="formValues[currentStep].mutational_frequency"  />
                          Mutational Frequency
                        </label>
                      </Field>
                    </div>
                    <Field v-slot="{ field }" name="download_detailed_b" type="checkbox" >
                      <label class=" flex flex-row gap-1 py-2">
                        <input type="checkbox" name="download_detailed_b" v-bind="field" v-model="formValues[currentStep].download_detailed_b"  />
                        Download detailed file for this step
                      </label>
                    </Field>
                </div>

                <!-- Step3a div -->
                <div class="flex flex-col border-b space-y-4">
                  <div class="">
                    <h1 class="text-xl"> Therapeutically targetable nodes</h1>
                  </div>
                  <div>
                    <p>*This step will incorporate nodes targetted by cancer-specific FDA approved therapies, clinical trial based therapies and experimental therapies</p>
                  </div>
                  <div class=" flex flex-col space-y-4 px-20">

                    <Accordion type="single" collapsible>
                      <AccordionItem value="fdaApproval">
                        <AccordionTrigger class="text-xl font-normal" @click="toggleFdaApproved">
                          Acquire nodes targeted by FDA approved therapies
                        </AccordionTrigger>
                        <AccordionContent>
                          <!-- Drug Category Field -->
                          <FormField
                            v-show="formValues[currentStep].fdaApproval"
                            v-slot="{ field }"
                            name="drugCategory"
                          >
                            <FormItem class="flex flex-col items-start justify-between rounded-lg px-2">
                              <FormLabel class=" text-xl font-normal">Choose Drug Category</FormLabel>
                              <div class="space-y-2 px-2"> 
                                <div 
                                  v-for="(type, index) in drugCategoryOptions" 
                                  :key="index" 
                                  class="flex items-center space-x-2"
                                >
                                  <input 
                                    type="checkbox" 
                                    :id="'drugCategory-' + index" 
                                    :value="type" 
                                    v-model="formValues[currentStep].drugCategory" 
                                    @change="validateField('drugCategory')" 
                                    class="form-checkbox"
                                  />
                                  <label :for="'drugCategory-' + index" class="text-gray-700">
                                    {{ type }}
                                  </label>
                                </div>
                              </div>
                              <span v-if="errors['drugCategory']" class="text-red-500">
                                {{ errors['drugCategory'] }}
                              </span>
                            </FormItem>
                          </FormField>
                        </AccordionContent>
                      </AccordionItem>
                    </Accordion>

                    <Accordion type="single" collapsible>
                      <AccordionItem value="clinicalTrial">
                        <AccordionTrigger class="text-xl font-normal" @click="toggleClinicalTrial">
                          Acquire nodes targeted by clinical trial based therapies
                        </AccordionTrigger>
                        <AccordionContent>
                          <!-- Drug Category Field -->
                          <FormField
                            v-show="formValues[currentStep].clinicalTrial"
                            v-slot="{ field }"
                            name="stage"
                          >
                            <FormItem class="flex flex-col items-start justify-between rounded-lg px-2">
                              <FormLabel class=" text-xl font-normal">Choose Clinical Trial Stage</FormLabel>
                              <div class="space-y-2 px-2"> 
                                <div 
                                  v-for="(type, index) in clinicalTrialOptions" 
                                  :key="index" 
                                  class="flex items-center space-x-2"
                                >
                                  <input 
                                    type="checkbox" 
                                    :id="'stage-' + index" 
                                    :value="type" 
                                    v-model="formValues[currentStep].stage" 
                                    @change="validateField('stage')" 
                                    class="form-checkbox"
                                  />
                                  <label :for="'stage-' + index" class="text-gray-700">
                                    {{ type }}
                                  </label>
                                </div>
                              </div>
                              <span v-if="errors['stage']" class="text-red-500">
                                {{ errors['stage'] }}
                              </span>
                            </FormItem>
                          </FormField>
                        </AccordionContent>
                      </AccordionItem>
                    </Accordion>

                    <Accordion type="single" collapsible>
                      <AccordionItem value="experimentalTherapy">
                        <AccordionTrigger class="text-xl font-normal" @click="toggleExperimentalTherapy">
                          Acquire nodes targeted by experimental therapies
                        </AccordionTrigger>
                        <AccordionContent>
                          <FormField v-show="formValues[currentStep].experimentalTherapy" v-slot="{ componentField }" name="zScore">
                            <FormItem class="flex items-center space-x-4">
                              <FormLabel class="text-xl font-normal whitespace-nowrap">
                                Filter Nodes through z-score values
                              </FormLabel>
                              <NumberField 
                                class="gap-2 w-60 h-10" 
                                v-bind="componentField" 
                                v-model="formValues[currentStep].zScore" 
                                :step="0.01"
                              >
                                <NumberFieldContent class="h-full">
                                  <NumberFieldDecrement class="h-full w-10" />
                                  <FormControl class="h-full">
                                    <NumberFieldInput class="h-full text-lg" />
                                  </FormControl>
                                  <NumberFieldIncrement class="h-full w-10" />
                                </NumberFieldContent>
                              </NumberField>
                            </FormItem>
                            <span v-if="errors['zScore']" class="text-red-500">{{ errors['zScore'] }}</span>
                          </FormField>
                        </AccordionContent>
                      </AccordionItem>
                    </Accordion>

                    
                  </div>

                  <Field v-slot="{ field }" name="download_detailed_c" type="checkbox" >
                    <label class=" flex flex-row gap-1 py-2">
                      <input type="checkbox" name="download_detailed_c" v-bind="field" v-model="formValues[currentStep].download_detailed_c"  />
                      Download detailed file for this step
                    </label>
                  </Field>
                </div>
                
                <!-- Step3b div -->
                <div class="flex flex-col border-b-2 border-black space-y-4">
                  <div class="">
                    <h1 class="text-xl"> Repair Pathways</h1>
                  </div>
                  <div>
                    <p>*This step will incorporate nodes from repair pathways which are activated in response to radiotherapy</p>
                  </div>
                  <div class=" flex flex-col space-y-4 px-20">
                    <Accordion type="single" collapsible>
                      <AccordionItem value="repairPath">
                        <AccordionTrigger class="text-xl font-normal" @click="toggleRepairPathways">
                          Acquire nodes from repair pathways
                        </AccordionTrigger>
                        <AccordionContent>
                          <FormField v-show="formValues[currentStep].repairPath" v-slot="{ componentField }" name="repairPathways">
                            <FormItem class="flex flex-col items-start justify-between rounded-lg">
                              <FormLabel class="text-xl font-normal">
                                Choose Repair Pathways
                              </FormLabel>
                              <div class="space-y-2 p-2">
                                <div 
                                  v-for="(type, index) in repairPathways" 
                                  :key="index" 
                                  class=" flex items-center space-x-2"
                                >
                                  <input 
                                    type="checkbox" 
                                    :id="'repairPathways-' + index" 
                                    :value="type" 
                                    v-model="formValues[currentStep].repairPathways" 
                                    @change="validateField('repairPathways')" 
                                    class="form-checkbox"
                                  />
                                  <label :for="'repairPathways-' + index" class="text-gray-700">
                                    {{ type }}
                                  </label>
                                </div>
                              </div>

                              <span v-if="errors['repairPathways']" class="text-red-500">
                                {{ errors['repairPathways'] }}
                              </span>
                            </FormItem>
                          </FormField>
                        </AccordionContent>
                      </AccordionItem>
                    </Accordion>

                    
                    
                  </div>

                  <Field v-slot="{ field }" name="download_detailed_d" type="checkbox" >
                    <label class=" flex flex-row gap-1 py-2">
                      <input type="checkbox" name="download_detailed_d" v-bind="field" v-model="formValues[currentStep].download_detailed_d"  />
                      Download detailed file for this step
                    </label>
                  </Field>
                  
                </div>

                <!-- Step4 div -->
                <div class="flex flex-col space-y-4 border-b-2 border-black">
                  <div>
                    <h1 class=" text-xl "> Cancer Specific Genes</h1>
                  </div>
                  <div>
                    <p>*This step will incorporate cancer-specific tumor supressor genes, oncogenes, driver genes, and panels</p>
                  </div>
                  <div class=" flex flex-col space-y-4 px-20 ">

                    <Accordion type="single" collapsible>
                      <AccordionItem value="cancerSpecificGenes">
                        <AccordionTrigger class="text-xl font-normal" @click="toggleCancerGenes">
                          Acquire cancer-specific genes
                        </AccordionTrigger>
                        <AccordionContent>
                          <!-- Drug Category Field -->
                          <FormField
                            v-show="formValues[currentStep].cancerSpecificGenes"
                            v-slot="{ field }"
                            name="genes"
                          >
                            <FormItem class="flex flex-col items-start justify-between rounded-lg px-2">
                              <FormLabel class=" text-xl font-normal">Choose gene type</FormLabel>
                              <div class="space-y-2 px-2"> 
                                <div 
                                  v-for="(type, index) in cancerSpecificGenes" 
                                  :key="index" 
                                  class="flex items-center space-x-2"
                                >
                                  <input 
                                    type="checkbox" 
                                    :id="'genes-' + index" 
                                    :value="type" 
                                    v-model="formValues[currentStep].genes" 
                                    @change="validateField('genes')" 
                                    class="form-checkbox"
                                  />
                                  <label :for="'genes-' + index" class="text-gray-700">
                                    {{ type }}
                                  </label>
                                </div>
                              </div>
                              <span v-if="errors['genes']" class="text-red-500">
                                {{ errors['genes'] }}
                              </span>
                            </FormItem>
                          </FormField>
                        </AccordionContent>
                      </AccordionItem>
                    </Accordion>
                    
                  </div>

                  <Field v-slot="{ field }" name="download_detailed" type="checkbox" >
                    <label class=" flex flex-row gap-1 py-2">
                      <input type="checkbox" name="download_detailed" v-bind="field" v-model="formValues[currentStep].download_detailed"  />
                      Download detailed file for this step
                    </label>
                  </Field>

                </div>

            </div>


            <div v-else-if="currentStep === 2" class=" flex flex-col space-y-4">
              <div class="flex flex-col border-b space-y-4">
                <div>
                  <h1 class=" text-xl "> Enrich Your Node Set</h1>
                </div>
                <div class="">
                  <p>*This step will enrich the node set using selected libraries from MSigDB and Enrichr</p>
                  <p>**There are 8 libraries from MSigDB</p>
                  <p>***There are 125 libraries from Enrichr</p>
                </div>
                <div class=" space-y-4 px-20">
                  <FormField v-slot="{ componentField, value }" name="database">
                    <FormItem class="flex items-center space-x-4">
                      <!-- Label -->
                      <FormLabel class="text-xl text-end font-normal whitespace-nowrap w-[150px]">
                        Database
                      </FormLabel>

                      <!-- Dropdown -->
                      <Select
                        v-model="formValues[currentStep].database"
                        v-bind="componentField"
                        @change="validateField('database')"
                      >
                        <FormControl>
                          <SelectTrigger class="w-[220px] h-[40px]">
                            <SelectValue
                              placeholder="Select a Database for Enrichment"
                              class="text-lg"
                            />
                          </SelectTrigger>
                        </FormControl>
                        <SelectContent>
                          <SelectGroup>
                            <SelectItem
                              v-for="(type, index) in database"
                              :key="index"
                              :value="type"
                            >
                              {{ type }}
                            </SelectItem>
                          </SelectGroup>
                        </SelectContent>
                      </Select>
                    </FormItem>
                  </FormField>
                  <span v-if="errors['database']" class="text-red-500">{{ errors['database'] }}</span>

                  <FormField v-slot="{ componentField }" name="minGeneSize">
                    <FormItem class="flex items-center space-x-4">
                      <FormLabel class="text-xl font-normal whitespace-nowrap w-[150px]">
                        Minimum Gene Size
                      </FormLabel>
                      <NumberField
                        class="flex items-center gap-2 w-60 h-10"
                        v-bind="componentField"
                        v-model="formValues[currentStep].minGeneSize"
                        :step="1"
                      >
                        <NumberFieldContent class="flex items-center h-full">
                          <NumberFieldDecrement class="h-full w-10" />
                          <FormControl class="h-full flex-grow">
                            <NumberFieldInput class="h-full text-xl" />
                          </FormControl>
                          <NumberFieldIncrement class="h-full w-10" />
                        </NumberFieldContent>
                      </NumberField>
                      <span
                        v-if="errors['minGeneSize']"
                        class="text-red-500 whitespace-nowrap"
                      >
                        {{ errors['minGeneSize'] }}
                      </span>
                    </FormItem>
                  </FormField>

                  <FormField v-slot="{ componentField }" name="maxGeneSize">
                    <FormItem class="flex items-center space-x-4">
                      <FormLabel class="text-xl font-normal whitespace-nowrap w-[150px]">
                        Maximum Gene Size
                      </FormLabel>

                      <NumberField
                        class="flex items-center gap-2 w-60 h-10"
                        v-bind="componentField"
                        v-model="formValues[currentStep].maxGeneSize"
                        :step="1"
                      >
                        <NumberFieldContent class="flex items-center h-full">
                          <NumberFieldDecrement class="h-full w-10" />
                          <FormControl class="h-full flex-grow">
                            <NumberFieldInput class="h-full text-xl" />
                          </FormControl>
                          <NumberFieldIncrement class="h-full w-10" />
                        </NumberFieldContent>
                      </NumberField>

                      <span
                        v-if="errors['maxGeneSize']"
                        class="text-red-500 whitespace-nowrap"
                      >
                        {{ errors['maxGeneSize'] }}
                      </span>
                    </FormItem>
                  </FormField>

                </div>
                <Field v-slot="{ field }" name="download_detailed" type="checkbox" >
                  <label class=" flex flex-row gap-1 py-2">
                    <input type="checkbox" name="download_detailed" v-bind="field" v-model="formValues[currentStep].download_detailed"  />
                    Download detailed file for this step
                  </label>
                </Field>
              </div>
              
              


            </div>

            <div v-if="currentStep === 3" class=" flex flex-col space-y-4">
              <div class="flex flex-col space-y-4 border-b">
                <div>
                  <h1 class=" text-xl "> Connecting nodes with edges</h1>
                </div>
                <div>
                  <p>*This step will connect the enriched set of nodes using the activations and inhibitions from the aforementioned databases.</p>
                </div>
                <div class=" flex flex-col space-y-4 px-20">
                  <FormField v-slot="{ field }" name="connect" type="checkbox" >
                    <label class="text-xl">
                      <input type="checkbox" name="connect" v-bind="field" v-model="formValues[currentStep].connect" />
                      Connect Edges
                    </label>
                  </FormField>
                  <p class="text-xl">Interactions are acquired from Signor, Omnipath, INDRA, Trrust</p>
                </div>
                <Field v-slot="{ field }" name="download_detailed" type="checkbox" >
                  <label class=" flex flex-row gap-1 py-2">
                    <input type="checkbox" name="download_detailed" v-bind="field" v-model="formValues[currentStep].download_detailed"  />
                    Download detailed file for this step
                  </label>
                </Field>
              </div>

            </div>

            <div v-if="currentStep === 4" class=" flex flex-col space-y-6">
              <div class="flex flex-col space-y-4 border-b">
                <div>
                  <h1 class=" text-xl"> Logical Rules Modelling</h1>
                </div>
                <div>
                  <p>*This step will use patient specific transcriptomic profile to construct the boolean rules.</p>
                </div>
                <div class=" flex flex-col space-y-4 px-20">
                  <FormField v-slot="{ field }" name="booleanModel" type="checkbox" >
                    <label class="text-xl">
                      <input type="checkbox" name="booleanModel" v-bind="field" v-model="formValues[currentStep].booleanModel" />
                      Construct Logical Rules
                    </label>
                  </FormField>
                </div>
                <Field v-slot="{ field }" name="download_detailed" type="checkbox" >
                  <label class=" flex flex-row gap-1 py-2">
                    <input type="checkbox" name="download_detailed" v-bind="field" v-model="formValues[currentStep].download_detailed"  />
                    Download detailed file for this step
                  </label>
                </Field>
              </div>
              
              

              

            </div>
    
              <!-- Navigation Buttons -->
            <div class="flex items-center justify-end w-full px-2 gap-5">
              <!-- Left-aligned Previous button -->
              <div>
                <Button
                  v-if="currentStep !== 0"
                  type="button"
                  @click="prevStep"
                  :disabled="currentStep === 0"
                  class=" w-[150px] h-[40px] text-lg"
                >
                  Previous
                </Button>
              </div>

              <div class="items-end">
                <Button
                  v-if="currentStep !== 0 && currentStep < steps.length - 1"
                  type="button"
                  @click="skipStep"
                  class=" w-[150px] h-[40px] text-lg"
                >
                  Skip
                </Button>
              </div>

              <!-- Right-aligned Next and Submit buttons -->
              <div class="items-end">
                <Button
                  v-if="currentStep < steps.length - 1"
                  type="submit"
                  class=" w-[150px] h-[40px] text-lg"
                >
                  Next
                </Button>
                <Button
                  v-else
                  type="submit"
                  class=" w-[170px] h-[40px] text-lg"
                >
                  Create Network
                </Button>
              </div>
            </div>
          </form>

          <div v-if="submitted" class=" flex flex-col justify-start items-center space-y-4 h-full">
            <!-- Title -->
            <h1 class="p-1 rounded-md text-center text-4xl font-bold">
              Creating Your Network
            </h1>

            <!-- Description -->
            <p class="text-lg text-center">
              Network is being created. You can download files once the network is completed.
            </p>

            <!-- Progress Section -->
            <div class=" flex flex-col justify-center items-center w-full h-1/2">
              <span class="text-lg text-end w-4/5 ">
                {{ progress }}% completed
              </span>
              <div class="w-4/5 flex justify-center">
                <Progress v-model="progress" class="w-full" />
              </div>
            </div>
          </div>
        </div>
  
        <!-- Display Section -->
        <div class=" w-1/6 space-y-2 px-2">
          <!-- Step 1 -->
          <div
            v-if="status[0]"
          >
          <Card class="">
            <!-- Card Header -->
            <CardHeader class="pb-3">
              <CardTitle class=" font-bold text-lg">
                Step 1
              </CardTitle>
              <CardDescription>
                {{ steps[0].title }}
              </CardDescription>
            </CardHeader>

            <!-- Card Content -->
            <CardContent class="grid gap-1">
              <ul>
                <li
                  v-for="(value, key) in formValues[0]"
                  :key="key"
                  v-if="value !== '' && value !== false"
                  class="flex justify-start border-b last:border-none text-gray-800 dark:text-gray-300 space-x-1"
                >
                  <span class="">{{ attributeNames[0][key] }}: {{ value }}</span>
                </li>
              </ul>
            </CardContent>
          </Card>
          </div>

          <!-- Step 2 -->
          <div v-if="status[1]" >
            <Card class="">
            <!-- Card Header -->
            <CardHeader class="pb-3">
              <CardTitle class=" font-bold text-lg">
                Step 2
              </CardTitle>
              <CardDescription>
                {{ steps[1].title }}
              </CardDescription>
            </CardHeader>

            <!-- Card Content -->
            <CardContent class="grid gap-1">
              <ul>
                <li
                  v-for="(value, key) in formValues[1]"
                  :key="key"
                  v-if="value !== '' && value !== false"
                  class="flex justify-start last:border-none text-gray-800 dark:text-gray-300 space-x-1"
                >
                  <span class="">{{ attributeNames[1][key] }}: {{ value }}</span>
                </li>
              </ul>
            </CardContent>
          </Card>
            
          </div>

          <!-- Repeat for Steps 3 to 7 -->
          <div v-if="status[2]" class="">
            <Card class="">
            <!-- Card Header -->
            <CardHeader class="pb-3">
              <CardTitle class=" font-bold text-lg">
                Step 3
              </CardTitle>
              <CardDescription>
                {{ steps[2].title }}
              </CardDescription>
            </CardHeader>

            <!-- Card Content -->
            <CardContent class="grid gap-1">
              <ul>
                <li
                  v-for="(value, key) in formValues[2]"
                  :key="key"
                  v-if="value !== '' && value !== false"
                  class="flex justify-start last:border-none text-gray-800 dark:text-gray-300 space-x-1"
                >
                  <span class="">{{ attributeNames[2][key] }}: {{ value }}</span>
                </li>
              </ul>
            </CardContent>
          </Card>
          </div>

          <!-- Steps 4 to 7 follow the same structure -->
          <div v-if="status[3]" class="">
            <Card class="">
            <!-- Card Header -->
            <CardHeader class="pb-3">
              <CardTitle class=" font-bold text-lg">
                Step 4
              </CardTitle>
              <CardDescription>
                {{ steps[3].title }}
              </CardDescription>
            </CardHeader>

            <!-- Card Content -->
            <CardContent class="grid gap-1">
              <ul>
                <li
                  v-for="(value, key) in formValues[3]"
                  :key="key"
                  v-if="value !== '' && value !== false"
                  class="flex justify-start last:border-none text-gray-800 dark:text-gray-300 space-x-1"
                >
                  <span class="">{{ attributeNames[3][key] }}: {{ value }}</span>
                </li>
              </ul>
            </CardContent>
          </Card>
          </div>

          <div v-if="status[4]" class="">
            <Card class="">
              <!-- Card Header -->
              <CardHeader class="pb-3">
                <CardTitle class=" font-bold text-lg">
                  Step 5
                </CardTitle>
                <CardDescription>
                  {{ steps[4].title }}
                </CardDescription>
              </CardHeader>

              <!-- Card Content -->
              <CardContent class="grid gap-1">
                <ul>
                  <li
                    v-for="(value, key) in formValues[4]"
                    :key="key"
                    v-if="value !== '' && value !== false"
                    class="flex justify-start last:border-none text-gray-800 dark:text-gray-300 space-x-1"
                  >
                    <span class="">{{ attributeNames[4][key] }}: {{ value }}</span>
                  </li>
                </ul>
              </CardContent>
            </Card>
          </div>


        </div>

      </div>
    </div>
  </template>
  
  
  <script setup>
import { ref, computed } from "vue";
import { useForm } from "vee-validate";
import { z } from "zod";
import { toast } from "@/components/ui/toast"; // Import your toast component
import FormMessage from "~/components/ui/form/FormMessage.vue";
import Button from "~/components/ui/button/Button.vue";
import FormStepper from "~/components/FormDisplay/formStepper.vue";
import { Checkbox } from '@/components/ui/checkbox'
import { Stepper, StepperDescription, StepperItem, StepperSeparator, StepperTitle, StepperTrigger } from '@/components/ui/stepper'
import FormDescription from "~/components/ui/form/FormDescription.vue";
import { Progress } from '@/components/ui/progress'
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from '@/components/ui/accordion'

// import { FormField } from "#build/components";

// import { useNuxtApp } from '#app'

// const { $axios } = useNuxtApp()

const cancerTypes = ref([]);
const progress = ref(13)
const isAccordionOpen = ref(true)

// const { data: count } = await useFetch('/api/count')

const fetchData = async () => {
  try {
    const apiHost = useRuntimeConfig().public.NUXT_PUBLIC_API_HOST
    const response = await useFetch(
      `${apiHost}/UI/CancerTypes/fetch-cancer-types/`

    );
    console.log(response.data);

    // if (response.data.value)
    // {
      cancerTypes.value = response.data.value.cancer_types;
      console.log(cancerTypes);
    // }
    // else 
    // {
    //   console.log("in else block");
    //   cancerTypes.value = ["kidney", "Eye", "Head and Neck", "Esophagus"]
    // }


  } catch (error) {
    console.error("Error fetching data:", error);
  }
};

fetchData();

const submitted = ref(false)

// Define schemas for each step
const stepSchemas = [
  z.object({
    cancerType: z.string().min(1, "Cancer type is required"),
  }),
  z.object({
    minlog2foldchange: z.number().min(-100, "Value cannot be less than -100"),
    maxlog2foldchange: z.number().max(100, "Value cannot be more than 100"),
    p_value: z.number().min(0, "Value cannot be below 0").max(0.99, "Value cannot go beyond this point"),
    download_detailed_a: z.boolean().default(false).optional(),
    mutational_frequency: z.boolean().default(false).optional(),
    download_detailed_b: z.boolean().default(false).optional(),
    fdaApproval: z.boolean().default(true).optional(),
    drugCategory: z.array(z.string().min(1, "Each drug category must be non-empty")).min(1, "At least one drug category is required"),
    clinicalTrial: z.boolean().default(false).optional(),
    stage: z.array(z.string().min(1, "Each stage must be non-empty")).min(1, "At least one stage of clinical trial is required"),
    experimentalTherapy: z.boolean().default(false).optional(),
    zScore: z.number().min(-99, "Value cannot be below -99").max(99, "Value cannot go beyond this point"),
    download_detailed_c: z.boolean().default(false).optional(),
    repairPath: z.boolean().default(false).optional(),
    repairPathways: z.array(z.string().min(1, "Each pathway must be non-empty")).min(1, "At least one repair pathway is required"),
    download_detailed_d: z.boolean().default(false).optional(),
    cancerSpecificGenes: z.boolean().default(false).optional(),
    genes: z.array(z.string().min(1, "Each gene must be non-empty")).min(1, "At least one stage of gene is required"),
    download_detailed: z.boolean().default(false).optional(),
  }),
  z.object({
    database: z.string().min(1, "Database is required"),
    minGeneSize: z.number().min(5, "Value cannot be less than 5"),
    maxGeneSize: z.number().max(1000, "Value cannot be more than 500"),
    download_detailed: z.boolean().default(false).optional(),
  }),
  z.object({
    connect: z.boolean().default(false).optional(),
    download_detailed: z.boolean().default(false).optional(),
  }),
  z.object({
    booleanModel: z.boolean().default(false).optional(),
    download_detailed: z.boolean().default(false).optional(),
  }),
];

const steps = [
  {
    step: 1,
    title: 'Choose Your Cancer Type',
  },
  {
    step: 2,
    title: 'Acquire Nodes',
  },
  {
    step: 3,
    title: 'Enrichment Analysis',
  },
  {
    step: 4,
    title: 'Connectivity Mapping',
  },
  {
    step: 5,
    title: 'Logical Rules Modelling',
  },
  
]

const drugCategoryOptions = [
  "Chemotherapy",
  "Targeted Therapy",
  "Immunotherapy",
  "Hormonal Therapy",
  "Unclassified"
]

const clinicalTrialOptions = [
  "Early Stage I",
  "Stage I",
  "Stage II",
  "Stage III",
  "Stage IV"
]

const repairPathways = [
  "DNA Damage Signaling ",
  "Direct Reversal Repair ",
  "Base Excision Repair",
  "Nucleotide Excision Repair",
  "Mismatch Repair",
  "Homologous Recombination Repair", 
  "Nonhomologous End Joining",
  "Translesion Synthesis" 
]

const database = [
  "MSigDB",
  "Enrichr",
  "Both"
]

const databases = [
  "Signor",
  "Omnipath",
  "INDRA",
  "Trrust"
]

const currentStep = ref(0);

let status = [
  true,
  false,
  false,
  false,
  false,
  false,
  false
]

const getStepState = (stepNumber) => {
  if (stepNumber < currentStep.value) return "completed"; // Step completed
  if (stepNumber === currentStep.value) return "active";  // Current step
  return "inactive";                                      // Not yet reached
};

const cancerSpecificGenes = [
  "Tumor supressor genes",
  "Oncogenes",
  "Driver Genes",
  "Nodes targetted by cancer-specific panels"
]

// Function to navigate to a specific step
const goToStep = (stepNumber) => {
  currentStep.value = stepNumber;
};

const formValues = ref([
  { cancerType: "" },
  { minlog2foldchange: -2 , maxlog2foldchange: 2, p_value: 0.5, download_detailed_a: false, mutational_frequency: false, download_detailed_b: false, fdaApproval: true, drugCategory: [], clinicalTrial: false, stage: [], experimentalTherapy: false, zScore: -2.5, download_detailed_c: false, repairPath: false, repairPathways: [], download_detailed_d: false, cancerSpecificGenes: false ,genes: [], download_detailed: false},
  { database: "", minGeneSize: 5, maxGeneSize: 500, download_detailed: false},
  { connect: false, download_detailed: false},
  { booleanModel: false, download_detailed: false}
]);

const attributeNames = [
  {cancerType: "Cancer Type"},
  { minlog2foldchange: "Minimum log2 Fold Change" , maxlog2foldchange: "Maximum log2 Fold Change", p_value: "p-Value", download_detailed_a: "Download Detailed File a", mutational_frequency: "Mutational Frequency", download_detailed_b: "Download Detailed File b", fdaApproval: "FDA Approved Therapies", drugCategory: "Drug Category", clinicalTrial: "Clinical Trial Based Therapies", stage: "Stages for Drug Trial", experimentalTherapy: "Experimental Therapies", zScore: "z-Score", download_detailed_c: "Download Detailed File c", repairPath: "Repair Pathway Nodes", repairPathways: "Repair Pathways", download_detailed_d: "Download Detailed File d", cancerSpecificGenes: "Cancer Specific Genes", genes: "Genes chosen", download_detailed: "Download Detailed File"},
  { database: "Database", minGeneSize: "Minimum Gene Size", maxGeneSize: "Minimum Gene Size", download_detailed: "Download Detailed File"},
  { connect: "Connect Edges", download_detailed: "Download Detailed File"},
  { booleanModel: "Boolean Rules Modelling", download_detailed: "Download Detailed File"}
]


console.log(attributeNames[0].cancerType)

const errors = ref({});
watch(
  () => currentStep.value,
  (newStep) => {
    if (formValues[newStep]?.cancerType) {
      validateField(cancerType);
    }
  }
);

// Toasts
const displayErrorToast = (message) => {
  toast({ title: "Error", description: message, variant: "error" });
};

const displaySuccessToast = (message) => {
  toast({ title: "Success", description: message, variant: "success" });
};

// Validation function
const validateField = (fieldName) => {
  const value = formValues.value[currentStep.value][fieldName];
  const schema = currentSchema.value;
  const fieldSchema = schema.shape[fieldName];

  if (fieldName === "drugCategory" && formValues.value[currentStep.value].fdaApproval) {
    if (!formValues.value[currentStep.value].drugCategory.length) {
      $set(errors, "drugCategory", "Please select at least one category.");
    } else {
      $delete(errors, "drugCategory");
    }
  }

  // Check for required validation only if the field is empty
  if (
    fieldSchema &&
    fieldSchema._def.tests.some(
      (test) => test.name === "min" && test.message === "Required"
    ) &&
    !value
  ) {
    errors[fieldName] = "Required";
  } else {
    // Reset error if field is not empty and valid
    try {
      fieldSchema.parse(value); // Validate field value
      errors[fieldName] = ""; // Clear error message
    } catch (err) {
      errors[fieldName] = err.errors[0]?.message || "";
    }
  }
};

const toggleFdaApproved = () => {
  // console.log(formValues.value[currentStep.value])
  console.log(formValues.value[currentStep.value].fdaApproval)
  formValues.value[currentStep.value].fdaApproval = !formValues.value[currentStep.value].fdaApproval;
  isAccordionOpen.value = !isAccordionOpen.value

  if (formValues.value[currentStep.value].fdaApproval) {
    console.log("in here")
    formValues.value[currentStep.value].drugCategory = [];
    delete errors['drugCategory'];
  }
}

const toggleClinicalTrial = () => {
  // console.log(formValues.value[currentStep.value])
  formValues.value[currentStep.value].clinicalTrial = !formValues.value[currentStep.value].clinicalTrial;

  if (!formValues.value[currentStep.value].clinicalTrial) {
    console.log("in here")
    formValues.value[currentStep.value].stage = [];
    delete errors['stage'];
  }
}

const toggleExperimentalTherapy = () => {
  // console.log(formValues.value[currentStep.value])
  formValues.value[currentStep.value].experimentalTherapy = !formValues.value[currentStep.value].experimentalTherapy;

  if (!formValues.value[currentStep.value].experimentalTherapy) {
    console.log("in here")
    formValues.value[currentStep.value].zScore = -2.5;
    delete errors['zScore'];
  }
}

const toggleRepairPathways = () => {
  // console.log(formValues.value[currentStep.value])
  formValues.value[currentStep.value].repairPath = !formValues.value[currentStep.value].repairPath;

  if (!formValues.value[currentStep.value].repairPath) {
    console.log("in here")
    formValues.value[currentStep.value].repairPathways = [];
    delete errors['repairPathways'];
  }
}

const toggleCancerGenes = () => {
  // console.log(formValues.value[currentStep.value])
  formValues.value[currentStep.value].cancerSpecificGenes = !formValues.value[currentStep.value].cancerSpecificGenes;

  if (!formValues.value[currentStep.value].cancerSpecificGenes) {
    console.log("in here")
    formValues.value[currentStep.value].genes = [];
    delete errors['genes'];
  }
}

const validateStep = () => {
  // if (currentStep.value === 2)
  // {
  //   validateField('drugCategory')

  // }
  const schema = stepSchemas[currentStep.value];
  try {
    schema.parse(formValues.value[currentStep.value]);
    errors.value = {};
    return true;
  } catch (err) {
    // console.log(errors.reduce((acc, curr)))
    errors.value = err.errors.reduce((acc, curr) => {
      acc[curr.path[0]] = curr.message;
      return acc;
    }, {});
    console.log(errors.value.cancerType)
    return false;
  }
};

// Submission handlers
const onSubmit = () => {
  if (!validateStep()) {
    displayErrorToast("Please fix the errors before proceeding.");
    return;
  }
  displaySuccessToast(`Step ${currentStep.value + 1} completed.`);
  nextStep();
};

const nextStep = () => {
  if (currentStep.value < steps.length - 1) {
    console.log(status[currentStep.value])
    currentStep.value++;
    status[currentStep.value] = true;
  } else {
    console.log("HERE")
    submitForm();
  }
};

const prevStep = () => {
  if (currentStep.value > 0) {
    currentStep.value--;
  }
};

const skipStep = () => {
  status[currentStep.value] = false;
  currentStep.value++;
  status[currentStep.value] = true;
}

const submitForm = async () => {
  const isFormValid = stepSchemas.every((schema, index) => {
    // Skip validation for steps marked as false in the status array
    if (!status[index]) {
      return true; // Treat steps with `false` status as valid (skipped)
    }
    try {
      schema.parse(formValues.value[index]);
      return true;
    } catch {
      return false;
    }
  });

  if (isFormValid) {
    // const apiHost = useRuntimeConfig().public.NUXT_PUBLIC_API_HOST;
    // const { data, error } = await useFetch("`${apiHost}/UI/CancerTypes/fetch-cancer-types/`", {
    //   method: "POST",
    //   headers: {
    //     "Content-Type": "application/json",
    //   },
    //   body: JSON.stringify(formValues.value),
    // });

    // if (data.value) {
    //   alert("Form submitted successfully: " + JSON.stringify(data.value));
    // } else if (error.value) {
    //   alert("Error submitting form: " + error.value.message);
    // }
    // console.log("Success");
    currentStep.value++;
    submitted.value = true;
    displaySuccessToast("Form submitted successfully!");
  } else {
    displayErrorToast("There are validation errors in the form.");
  }
};

  </script>
  
  
  <style>
  
  </style>
  